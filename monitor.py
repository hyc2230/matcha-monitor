import os
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone, timedelta

URL = "https://www.marukyu-koyamaen.net/category/select/cid/312"
STATE_FILE = "last_hash.txt"
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")

SHIPPING_KEYWORDS = [
    "台湾", "台灣", "Taiwan", "taiwan",
    "海外", "国際", "国外",
    "配送", "発送", "送料",
    "overseas", "international", "shipping",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ja,zh-TW;q=0.9,en-US;q=0.8",
}


def send_notification(added: list[str], removed: list[str]):
    tw_time = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
    lines = [f"🚨 **丸久小山園「配送／台灣」相關資訊有變動！**\n時間：{tw_time}\n連結：{URL}"]

    if added:
        lines.append("\n**【新增內容】**\n" + "\n".join(f"+ {x}" for x in added))
    if removed:
        lines.append("\n**【移除內容】**\n" + "\n".join(f"- {x}" for x in removed))

    content = "\n".join(lines)[:1900]
    print(content)

    if not DISCORD_WEBHOOK_URL:
        print("未設定 DISCORD_WEBHOOK_URL，略過推播。")
        return

    resp = requests.post(DISCORD_WEBHOOK_URL, json={"content": content}, timeout=10)
    resp.raise_for_status()


def get_shipping_lines() -> list[str]:
    resp = requests.get(URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    resp.encoding = resp.apparent_encoding

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript", "meta", "link"]):
        tag.decompose()

    target = soup.body or soup
    raw_lines = target.get_text(separator="\n", strip=True).splitlines()

    matched = []
    seen = set()
    for line in raw_lines:
        clean = " ".join(line.split())
        if not clean or clean in seen:
            continue
        if any(kw.lower() in clean.lower() for kw in SHIPPING_KEYWORDS):
            seen.add(clean)
            matched.append(clean)

    return matched


def main():
    current_lines = get_shipping_lines()
    current_text = "\n".join(current_lines)

    last_text = ""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            last_text = f.read().strip()

    if not last_text or (len(last_text) == 64 and "\n" not in last_text):
        print("初始化完成：已記錄目前頁面的配送相關文字。")
    elif current_text != last_text:
        last_set = set(last_text.splitlines())
        curr_set = set(current_lines)
        added = [x for x in current_lines if x not in last_set]
        removed = [x for x in last_text.splitlines() if x not in curr_set]
        send_notification(added, removed)
    else:
        print("配送相關資訊無變動。")

    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write(current_text)


if __name__ == "__main__":
    main()
