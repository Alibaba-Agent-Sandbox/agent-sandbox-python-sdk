"""Bind a control call to a client without mutating a shared connection or credential."""
import re

from ._transport import _TEAM_KEY_ONLY, _endpoint_url, _headers


def _origin(url):
    return (url.scheme, url.host, url.port) if url is not None else None


def pop_endpoint(endpoint, api_url):
    if endpoint is not None and api_url is not None and _origin(_endpoint_url(endpoint)) != _origin(_endpoint_url(api_url)):
        raise ValueError("endpoint and api_url must identify the same POP origin")
    return str(_endpoint_url(endpoint if endpoint is not None else api_url))


def gateway_endpoint(pop, sandbox_endpoint, domain):
    if domain is not None:
        if not isinstance(domain, str) or not domain or any(c in domain for c in "/\\@?#"):
            raise ValueError("domain must be a domain name")
        from_domain = _endpoint_url("https://api." + domain)
        if sandbox_endpoint is not None and _origin(_endpoint_url(sandbox_endpoint)) != _origin(from_domain):
            raise ValueError("domain and sandbox_endpoint must identify the same gateway")
        return from_domain
    if sandbox_endpoint is not None:
        return _endpoint_url(sandbox_endpoint)
    match = re.fullmatch(r"sandbox\.([a-z0-9-]+)\.aliyuncs\.com", pop.host)
    if match and not match[1].endswith("-vpc") and pop.scheme == "https" and pop.port is None:
        return _endpoint_url(f"https://api.{match[1]}.e2b.fc.aliyuncs.com")
    return None


def _official_pop_region(url):
    if url.scheme != "https" or url.port is not None:
        return None
    match = re.fullmatch(r"sandbox(?:-vpc)?\.([a-z0-9-]+)\.aliyuncs\.com", url.host)
    return (match[1].removesuffix("-vpc") or None) if match else None


def _official_gateway_region(url):
    if url is None or url.scheme != "https" or url.port is not None:
        return None
    match = re.fullmatch(r"api\.([a-z0-9]+(?:-[a-z0-9]+)*?)(-vpc)?\.(?:sandbox|e2b\.fc)\.aliyuncs\.com", url.host)
    return match[1] if match else None


def scoped_client(client, values, defaults=None):
    old_pop = client._transport._endpoint
    new_pop = old_pop if values["api_url"] is None else _endpoint_url(values["api_url"])
    current = client._current_sandboxes
    old_gateway, old_key, old_team = current.endpoint, current._key, current._team_id
    same_pop = _origin(new_pop) == _origin(old_pop)
    region = _official_pop_region(new_pop)
    same_region = region is not None and region == _official_pop_region(old_pop)
    explicit_gateway = values["sandbox_endpoint"] is not None or values["domain"] is not None
    default_gateway = gateway_endpoint(old_pop, None, None)
    selected_gateway = old_gateway is not None and _origin(old_gateway) != _origin(default_gateway)
    keep_gateway = same_pop or (same_region and selected_gateway)
    gateway = (old_gateway if keep_gateway and not explicit_gateway else
               gateway_endpoint(new_pop, values["sandbox_endpoint"], values["domain"]))
    key, team = values["api_key"], values["api_key_team_id"]
    explicit_ram = values["credential"] is not None
    if not same_pop and not explicit_ram and (key is None or team is None):
        raise ValueError("supply a credential or a Team API key and Team ID for the new POP origin")
    same_gateway = _origin(old_gateway) == _origin(gateway)
    reuse_ram = (same_pop and old_key is None and key is None and team is None
                 and client._transport._credential is not _TEAM_KEY_ONLY)
    ram_for_local_gateway = (explicit_ram or reuse_ram) and same_region and region == _official_gateway_region(gateway)
    if explicit_gateway and not same_gateway and not ram_for_local_gateway and (key is None or team is None):
        raise ValueError("supply a Team API key and Team ID for the new Sandbox gateway")
    explicit_key = key is not None
    if key is None and team is None and same_gateway and not explicit_ram:
        key, team = old_key, old_team
    chosen_credential = values["credential"]
    if chosen_credential is None:
        chosen_credential = _TEAM_KEY_ONLY if explicit_key else client._transport._credential
    same_identity = chosen_credential is client._transport._credential and key == old_key and team == old_team
    safe_defaults = same_pop and same_gateway and same_identity
    defaults = defaults or client._connection_defaults
    headers = dict(defaults.api_headers) if safe_defaults else {}
    headers.update(_headers(values["api_headers"]))
    options = defaults.override({**values, "api_headers": None})
    view = type(client)(
        endpoint=str(new_pop), credential=chosen_credential,
        sandbox_endpoint=str(gateway) if gateway is not None else None,
        api_key=key, api_key_team_id=team, api_headers=headers, request_timeout=options.request_timeout,
        proxy=options.proxy, logger=options.logger, debug=options.debug,
        sandbox_url=options.sandbox_url if safe_defaults else values.get("sandbox_url"),
        retries=options.retries if options.retries_explicit else None,
        api_client=client._transport.api_client if safe_defaults else None,
    )
    if explicit_key or explicit_ram:
        view._use_team_key_resources = explicit_key and not explicit_ram
    else:
        view._use_team_key_resources = bool(key and client._use_team_key_resources)
    return view
