"""Regression tests for WebResult.looks_like_junk().

Guards the fix for the Cloudflare false-positive: the bare word "cloudflare"
appears in the body of every legitimate cloudflare.com page and must NOT flag
the page as a bot-detection interstitial.
"""

from hyperresearch.web.base import WebResult


def _result(title: str, content: str) -> WebResult:
    return WebResult(url="https://example.com/", title=title, content=content)


def test_legit_cloudflare_page_is_not_junk():
    """A real cloudflare.com doc page mentions 'cloudflare' throughout but is
    genuine content, not a bot challenge — it must pass the junk filter."""
    body = (
        "Cloudflare Workers let you deploy serverless code instantly across the "
        "globe. This page from developers.cloudflare.com explains how Cloudflare "
        "routes requests, how the Cloudflare cache works, and how to configure a "
        "Cloudflare Worker with Wrangler. " * 20
    )
    assert _result("Cloudflare Workers · Cloudflare Docs", body).looks_like_junk() is None


def test_real_cloudflare_challenge_is_junk():
    """The actual CF interstitial ('Just a moment...' / 'Checking your browser')
    must still be caught."""
    body = (
        "Just a moment... Checking your browser before accessing the site. "
        "This process is automatic. Your browser will redirect to your requested "
        "content shortly. Please allow up to 5 seconds. Ray ID: 8f2a1b3c4d. " * 10
    )
    reason = _result("Just a moment...", body).looks_like_junk()
    assert reason is not None
    assert "Bot detection" in reason


def test_attention_required_title_still_junk():
    """'Attention Required! | Cloudflare' challenge title must still be caught
    (via the 'attention required' signal, not the bare 'cloudflare' word)."""
    body = (
        "Attention Required! You have been blocked. Please complete the security "
        "check to access this site. Sorry for the inconvenience. " * 15
    )
    reason = _result("Attention Required! | Cloudflare", body).looks_like_junk()
    assert reason is not None
    assert "Bot detection" in reason


def test_docs_about_ray_id_and_captcha_are_not_junk():
    """Cloudflare's own Ray ID reference, Turnstile docs and Error 1020 page are
    short pages about those words. They were rejected as bot pages (seen
    2026-12-12 on developers.cloudflare.com); the words alone do not count."""
    ray = (
        "A Cloudflare Ray ID is an identifier given to every request that goes "
        "through Cloudflare. Ray IDs are particularly useful when evaluating "
        "Security Events for patterns or false positives. Look up the Ray ID in "
        "the cf-ray response header or in your logs. " * 3
    )
    assert _result("Cloudflare Ray ID · Cloudflare Fundamentals docs", ray).looks_like_junk() is None
    turnstile = (
        "Turnstile is Cloudflare's smart CAPTCHA alternative. It can be embedded "
        "into any website without sending traffic through Cloudflare and works "
        "without showing visitors a CAPTCHA. Migrate from reCAPTCHA in minutes. " * 3
    )
    assert _result("Cloudflare Turnstile · Cloudflare Turnstile docs", turnstile).looks_like_junk() is None
    e1020 = (
        "Error 1020: Access denied. A client or browser is blocked by a Cloudflare "
        "customer's firewall rule. Provide the website owner with a screenshot of "
        "the 1020 error message you received, including the Ray ID shown on it. " * 3
    )
    assert _result("Error 1020: Access denied · Cloudflare Support docs", e1020).looks_like_junk() is None


def test_block_page_with_a_ray_id_value_is_still_junk():
    """A real block page carries a Ray ID value, which a docs page does not."""
    body = (
        "Access denied. Error code 1020. You do not have access to example.com. "
        "The site owner may have set restrictions that prevent you from accessing "
        "the site. Ray ID: 8f2a1b3c4d5e6f70. Performance and security by the "
        "network. Please contact the site owner for access or try loading the page again. "
        "Your IP address was recorded with this request for the site owner to review."
    )
    reason = _result("Access denied | example.com", body).looks_like_junk()
    assert reason is not None and "Bot detection" in reason
