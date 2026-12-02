import urllib.request

url = "https://raw.githubusercontent.com/ayesha-hannure/Indian-Sign-Language-dataset/master/README.md"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
content = urllib.request.urlopen(req, timeout=10).read().decode("utf-8")
print(content)
