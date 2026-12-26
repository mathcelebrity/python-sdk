"""Official MathCelebrity Python SDK. It needs nothing but Python 3.8 or newer."""
import base64
import hashlib
import hmac
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request

__version__ = "1.2.0"
__all__ = ["MathCelebrityAPI", "MathCelebrityOAuth", "MathCelebrityError"]
API = "https://api.mathcelebrity.com"


class MathCelebrityError(Exception):
    """The API refused a call. status is the HTTP status, body the decoded reply, retry_after the seconds to wait after a 429."""

    def __init__(self, status, body=None, headers=None):
        b = body if isinstance(body, dict) else {}
        why = b.get("error_description") or b.get("detail") or b.get("error") or b.get("title") or ""
        super().__init__(f"API Error: {status} {why}".strip())
        self.status = status
        self.code = b.get("code") or b.get("error")
        self.body = body
        wait = (headers.get("Retry-After") if headers else None) or ""
        self.retry_after = int(wait) if wait.isdigit() else None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    # A redirect is never followed, so a key or token cannot travel to another address
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _decode(raw):
    text = raw.decode("utf-8", "replace")
    try:
        return json.loads(text) if text else None
    except ValueError:
        return text


def _send(url, data, headers, timeout):
    headers = {"Accept": "application/json", "User-Agent": "MathCelebrity-Python-SDK/" + __version__, **headers}
    try:
        with _opener.open(urllib.request.Request(url, data=data, headers=headers, method="POST"), timeout=timeout) as r:
            status, body, got = r.status, _decode(r.read()), r.headers
    except urllib.error.HTTPError as e:
        with e:
            raise MathCelebrityError(e.code, _decode(e.read()), e.headers) from None
    if isinstance(body, str):
        raise MathCelebrityError(status, {"error": "The reply was not JSON"}, got)
    return body


class MathCelebrityAPI:
    """Calls the API with an API key, or with an OAuth access token."""

    def __init__(self, api_key, base_url=API, timeout=30):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, endpoint, data=None):
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        return _send(f"{self.base_url}/{endpoint}", json.dumps(data or {}).encode(), headers, self.timeout)

    # math:solve
    def solve(self, problem):
        return self._request("solve", {"problem": problem})

    def random(self, topic=None, grade=None, difficulty=None, standard=None):
        """One practice problem. All filters are optional."""
        filters = {"topic": topic, "grade": grade, "difficulty": difficulty, "standard": standard}
        return self._request("random", {k: v for k, v in filters.items() if v is not None})

    def solution(self, problem):
        """Plain-text answer and steps."""
        return self._request("v1/solutions", {"problem": problem})

    # quiz:generate
    def quiz(self, options=None):
        """One random quiz question."""
        return self._request("randomquiz", options)

    def quiz_questions(self, calculator_id, count=5):
        """1 to 20 questions of one calculator."""
        return self._request("v1/quizzes", {"calculator_id": calculator_id, "count": count})

    # puzzle:generate
    def sudoku(self):
        return self._request("sudoku")

    def anagram(self):
        return self._request("anagram")

    # math:read
    def define(self, word):
        return self._request("define", {"word": word})

    def subjects(self):
        return self._request("subjects")

    def calculators(self):
        return self._request("calculators")

    # catalog:read
    def products(self):
        return self._request("products")


class MathCelebrityOAuth:
    """Connects a MathCelebrity member to your app: OAuth 2.0 authorization code with PKCE.

    Leave client_secret out in mobile and desktop apps.
    """

    def __init__(self, client_id, client_secret=None, redirect_uri=None, base_url=API, timeout=30):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def authorization_url(self, scopes):
        """Returns (url, state, code_verifier). Keep the last two in this person's session, then send the person to url."""
        state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        query = urllib.parse.urlencode({
            "response_type": "code", "client_id": self.client_id, "redirect_uri": self.redirect_uri, "scope": _scopes(scopes),
            "state": state, "code_challenge": challenge, "code_challenge_method": "S256",
        })
        return f"{self.base_url}/oauth/authorize?{query}", state, verifier

    def exchange(self, return_url, state, code_verifier):
        """Give it the full address the person came back to, and the two values you kept. Returns the tokens."""
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(return_url).query))
        if not state or not hmac.compare_digest(q.get("state", "").encode(), state.encode()):
            raise ValueError("The state does not match. Start the connection again.")
        if q.get("iss") != self.base_url:
            raise ValueError("The answer did not come from MathCelebrity.")
        if q.get("error"):
            raise MathCelebrityError(400, {"error": q["error"], "error_description": q.get("error_description", "")})
        if not q.get("code"):
            raise ValueError("There is no code in the address.")
        return self._post("token", grant_type="authorization_code", code=q["code"], redirect_uri=self.redirect_uri, code_verifier=code_verifier)

    def refresh(self, refresh_token):
        """A refresh token works once. Save the new one before you use the new access token, and never refresh twice at the same time."""
        return self._post("token", grant_type="refresh_token", refresh_token=refresh_token)

    def client_credentials(self, scopes):
        """For calls that belong to no person. Only for apps with a secret that MathCelebrity has allowed to do this."""
        return self._post("token", grant_type="client_credentials", scope=_scopes(scopes))

    def revoke(self, token):
        """Ends the connection the token belongs to."""
        self._post("revoke", token=token)

    def _post(self, what, **fields):
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if self.client_secret:
            headers["Authorization"] = "Basic " + base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        else:
            fields["client_id"] = self.client_id
        return _send(f"{self.base_url}/oauth/{what}", urllib.parse.urlencode(fields).encode(), headers, self.timeout)


def _scopes(scopes):
    return scopes if isinstance(scopes, str) else " ".join(scopes)
