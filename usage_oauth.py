# Connects a MathCelebrity member from the command line.
# Register the app at https://www.mathcelebrity.com/developer-apps.php as an app without a secret, with the return address below.
from mathcelebrity import MathCelebrityAPI, MathCelebrityOAuth

oauth = MathCelebrityOAuth("YOUR_CLIENT_ID", redirect_uri="http://127.0.0.1:3000/callback")
url, state, verifier = oauth.authorization_url(["math:solve"])
print("Open this address, choose Allow, then paste the address you land on (the page itself will not load):")
print(url)
tokens = oauth.exchange(input("> ").strip(), state, verifier)
print(MathCelebrityAPI(tokens["access_token"]).solve("2x + 5 = 15"))
