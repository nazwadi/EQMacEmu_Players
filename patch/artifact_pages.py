"""
The source artifact pages, at the site's top level: /artifact/, every file registered, and /artifact/<sha256>/, one
file, addressed by the SHA-256 of its bytes. Each gives the checksum, the size, the pinned address to fetch the file
from, one command to check it, and the message sources it supports. The files themselves are never served.

A file is staff-only until it is published (SourceArtifact.published). Neither page is indexed by search engines
(noindex, follow: robots meta and X-Robots-Tag), and neither is in the sitemap.
"""
import shlex
from itertools import groupby

from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse

from .artifacts import GIT
from .citation import breadcrumbs, site_url
from .models import PatchSource, SourceArtifact

ROBOTS = 'noindex, follow'


def visible_artifacts(user):
    """The artifacts this visitor may see: the published ones, or all of them for staff."""
    artifacts = SourceArtifact.objects.all()
    if not (user.is_authenticated and user.is_staff):
        artifacts = artifacts.filter(published=True)
    return artifacts


def verify_command(artifact) -> str:
    """One command that prints the file's checksum from its pinned address."""
    return f'curl -sfS {shlex.quote(artifact.fetch_url)} | sha256sum'


def group_label(artifact) -> str:
    """The heading an artifact is listed under on the index: its source, else its repository or site."""
    if artifact.source_id:
        return artifact.source.name
    if artifact.kind == GIT:
        return artifact.repository
    from urllib.parse import urlsplit
    return (urlsplit(artifact.original_url).hostname or '').removeprefix('www.')


def _noindex(response):
    response['X-Robots-Tag'] = ROBOTS
    return response


def artifact_index(request):
    """Every file this visitor may see, under its source, with how many messages it supports."""
    artifacts = list(visible_artifacts(request.user).select_related('source')
                     .prefetch_related('copies', 'imports'))
    for artifact in artifacts:
        artifact.message_count = len({c.patch_message_id for c in artifact.copies.all()}
                                     | {i.patch_message_id for i in artifact.imports.all()})
    artifacts.sort(key=lambda a: (group_label(a).lower(), a.kind, a.label.lower(), a.dated))
    groups = [(label, list(rows)) for label, rows in groupby(artifacts, key=group_label)]
    return _noindex(render(request, 'patch/artifacts.html', {
        'groups': groups,
        'total': len(artifacts),
        'private': sum(not a.published for a in artifacts),
        'canonical_url': site_url(reverse('artifact:index')),
        'robots': ROBOTS,
        'breadcrumbs': breadcrumbs(('Source files', reverse('artifact:index'))),
    }))


def artifact_detail(request, sha256: str):
    """One file: its checksum and size, where to fetch it, how to check it, and the messages it supports."""
    if sha256 != sha256.lower():  # one address per file: the checksum as sha256sum prints it
        return redirect('artifact:detail', sha256=sha256.lower(), permanent=True)
    artifact = visible_artifacts(request.user).select_related('source').filter(sha256=sha256).first()
    if artifact is None:
        raise Http404('No file with this checksum is listed.')
    copies = list(artifact.copies.select_related('patch_message').order_by(
        'patch_message__patch_date', 'patch_message__patch_number_this_date', 'position'))
    credited = _credited_source_ids({copy.patch_message_id for copy in copies})
    for copy in copies:
        copy.is_credited = copy.pk in credited
    imports = list(artifact.imports.select_related('patch_message').order_by(
        'patch_message__patch_date', 'patch_message__patch_number_this_date'))
    visible = set(visible_artifacts(request.user).values_list('pk', flat=True))
    return _noindex(render(request, 'patch/artifact.html', {
        'artifact': artifact,
        'copies': copies,
        'imports': imports,
        'other_copies': [a for a in artifact.other_copies() if a.pk in visible],
        'also_at': artifact.also_at.split(),
        'verify_command': verify_command(artifact),
        'canonical_url': site_url(artifact.get_absolute_url()),
        'robots': ROBOTS,
        'breadcrumbs': breadcrumbs(('Source files', reverse('artifact:index')),
                                   (artifact.label, artifact.get_absolute_url())),
    }))


def _credited_source_ids(message_ids) -> set:
    """The credited source (the first listed) of each of these messages."""
    firsts = {}
    for pk, message_id in (PatchSource.objects.filter(patch_message_id__in=message_ids)
                           .order_by('patch_message_id', 'position', 'id').values_list('pk', 'patch_message_id')):
        firsts.setdefault(message_id, pk)
    return set(firsts.values())
