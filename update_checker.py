import json
import re
import urllib.request
import urllib.error

_GITHUB_API_BASE = "https://api.github.com"

_SEMVER_RE = re.compile(
    r"^(?P<major>0|[1-9]\d*)"
    r"\.(?P<minor>0|[1-9]\d*)"
    r"\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+(?P<build>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)


def normalize_version(value):
    value = (value or "").strip()
    if value.lower().startswith("v"):
        return value[1:].strip()
    return value


def extract_version(text):
    if not text:
        return ""
    match = re.search(
        r"\bv?(\d+\.\d+\.\d+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?)\b",
        str(text),
        flags=re.IGNORECASE,
    )
    if not match:
        return ""
    return normalize_version(match.group(1))


def parse_semver(version):
    version = normalize_version(version)
    match = _SEMVER_RE.match(version)
    if not match:
        extracted = extract_version(version)
        if extracted and extracted != version:
            return parse_semver(extracted)
        return None

    major = int(match.group("major"))
    minor = int(match.group("minor"))
    patch = int(match.group("patch"))
    prerelease = match.group("prerelease") or ""

    prerelease_ids = []
    if prerelease:
        for ident in prerelease.split("."):
            if ident.isdigit():
                prerelease_ids.append((0, int(ident)))
            else:
                prerelease_ids.append((1, ident))

    return major, minor, patch, tuple(prerelease_ids)


def compare_semver(a, b):
    """
    Semantic Versioning 2.0.0 precedence:
    - Compare MAJOR, MINOR, PATCH numerically.
    - A version without prerelease > a version with prerelease.
    - Otherwise compare prerelease identifiers.
    """
    a_parsed = parse_semver(a)
    b_parsed = parse_semver(b)
    if not a_parsed or not b_parsed:
        raise ValueError("Invalid semantic version.")

    a_major, a_minor, a_patch, a_pre = a_parsed
    b_major, b_minor, b_patch, b_pre = b_parsed

    core_a = (a_major, a_minor, a_patch)
    core_b = (b_major, b_minor, b_patch)
    if core_a != core_b:
        return -1 if core_a < core_b else 1

    if not a_pre and not b_pre:
        return 0
    if not a_pre and b_pre:
        return 1
    if a_pre and not b_pre:
        return -1

    for a_id, b_id in zip(a_pre, b_pre):
        if a_id == b_id:
            continue
        return -1 if a_id < b_id else 1

    if len(a_pre) == len(b_pre):
        return 0
    return -1 if len(a_pre) < len(b_pre) else 1


def is_newer_version(current_version, latest_version):
    return compare_semver(latest_version, current_version) > 0


def _request_json(url, timeout, token=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "PortableX-Updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = (token or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        return json.loads(data.decode("utf-8"))
    except urllib.error.HTTPError as e:
        status = getattr(e, "code", None)
        try:
            body = e.read().decode("utf-8", errors="ignore")
        except Exception:
            body = ""

        hint = ""
        if status == 404:
            hint = (
                "Repo not found, or the token has no access. "
                "GitHub may return 404 for private repos when the token/user lacks access."
            )
        elif status == 401:
            hint = "Unauthorized. Your Updates/GitHubToken may be invalid or expired."
        elif status == 403:
            hint = "Forbidden. Token may lack repo access, or you hit a rate limit."

        details = ""
        try:
            payload = json.loads(body) if body else {}
            if isinstance(payload, dict) and payload.get("message"):
                details = str(payload.get("message"))
        except Exception:
            details = ""

        parts = [f"GitHub API error {status or ''}".strip()]
        if details:
            parts.append(details)
        if hint:
            parts.append(hint)
        raise RuntimeError(" - ".join(parts)) from None


def github_latest_release_url(repo):
    repo = (repo or "").strip()
    if not repo or "/" not in repo:
        raise ValueError("Repo must be in the form 'owner/repo'.")
    return f"{_GITHUB_API_BASE}/repos/{repo}/releases/latest"


def github_repo_url(repo):
    repo = (repo or "").strip()
    if not repo or "/" not in repo:
        raise ValueError("Repo must be in the form 'owner/repo'.")
    return f"{_GITHUB_API_BASE}/repos/{repo}"


def verify_github_repo_access(repo, token, timeout=6.0):
    """
    Verifies that `token` can access the given repo (useful for private repos).
    Raises RuntimeError on failure.
    """
    url = github_repo_url(repo)
    payload = _request_json(url, timeout=timeout, token=token)
    if not isinstance(payload, dict) or not str(payload.get("full_name") or "").strip():
        raise RuntimeError("Unexpected response from GitHub.")
    return True


def verify_github_repo_metadata_only(repo, token, timeout=6.0):
    """
    Best-effort check that `token` can access repo metadata but does NOT have
    broader repo read permissions (like Contents/Commits).

    GitHub does not expose fine-grained token permissions directly via the API,
    so we probe endpoints that typically require more than metadata and reject
    the token if any succeed.
    """
    verify_github_repo_access(repo, token, timeout=timeout)

    probes = [
        # Typically requires Contents permission.
        f"{_GITHUB_API_BASE}/repos/{repo}/contents/",
        # Typically requires read access to commits / contents.
        f"{_GITHUB_API_BASE}/repos/{repo}/commits?per_page=1",
    ]

    for url in probes:
        try:
            payload = _request_json(url, timeout=timeout, token=token)
        except Exception:
            # If the probe fails (403/404/etc), treat it as "no extra access".
            continue
        # Probe succeeded -> token can read more than metadata.
        if payload is not None:
            raise RuntimeError(
                "Ownership token has extra permissions. Create a fine-grained token with repository access but only Metadata permission."
            )

    return True


def get_latest_github_release(repo, timeout=6.0, token=None):
    repo = (repo or "").strip()
    url = github_latest_release_url(repo)

    payload = _request_json(url, timeout=timeout, token=token)
    if not isinstance(payload, dict):
        raise RuntimeError("Unexpected response from GitHub.")

    tag = str(payload.get("tag_name") or "").strip()
    name = str(payload.get("name") or "").strip()
    html_url = str(payload.get("html_url") or "").strip()
    published_at = str(payload.get("published_at") or "").strip()
    body = str(payload.get("body") or "").strip()

    assets = payload.get("assets") if isinstance(payload.get("assets"), list) else []
    normalized_assets = []
    for asset in assets or []:
        if not isinstance(asset, dict):
            continue
        try:
            size = int(asset.get("size") or 0)
        except Exception:
            size = 0
        normalized_assets.append(
            {
                "id": asset.get("id"),
                "name": str(asset.get("name") or "").strip(),
                "size": size,
                "content_type": str(asset.get("content_type") or "").strip(),
                # GitHub API URL for this asset. With `Accept: application/octet-stream` it redirects to the binary.
                "api_url": str(asset.get("url") or "").strip(),
                "browser_download_url": str(asset.get("browser_download_url") or "").strip(),
                "updated_at": str(asset.get("updated_at") or "").strip(),
            }
        )

    def _asset_score(asset_dict):
        n = (asset_dict.get("name") or "").lower()
        score = 0
        if n.endswith(".exe"):
            score += 100
        if n.endswith(".zip"):
            score += 40
        if "installer" in n or "setup" in n:
            score += 80
        if "portable x" in n or "portablex" in n:
            score += 60
        return score

    preferred_asset = None
    if normalized_assets:
        # Highest score wins; tie-breaker: larger size.
        preferred_asset = sorted(
            normalized_assets,
            key=lambda a: (_asset_score(a), int(a.get("size") or 0)),
            reverse=True,
        )[0]

    tag_candidate = extract_version(tag) or normalize_version(tag)
    name_candidate = extract_version(name) or normalize_version(name)

    version = ""
    for candidate in (tag_candidate, name_candidate):
        if candidate and parse_semver(candidate):
            version = candidate
            break
    if not version:
        version = tag_candidate or name_candidate

    return {
        "repo": repo,
        "api_url": url,
        "release_id": payload.get("id"),
        "version": version,
        "tag_version_candidate": tag_candidate,
        "name_version_candidate": name_candidate,
        "tag_name": tag,
        "name": name,
        "html_url": html_url,
        "published_at": published_at,
        "body": body,
        "assets": normalized_assets,
        "preferred_asset": preferred_asset or {},
    }
