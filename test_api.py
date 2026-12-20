import requests

url = "https://api.github.com/users/octocat"

try:
    response = requests.get(url, timeout=10)
    print("Status Code:", response.status_code)

    data = response.json()
    print("Username:", data["login"])
    print("Name:", data["name"])
    print("Public Repos:", data["public_repos"])
except requests.exceptions.RequestException as e:
    print("Connection Error:", e)