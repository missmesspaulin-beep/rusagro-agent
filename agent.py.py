


import feedparser
import requests
import time
import sqlite3

BOT_TOKEN = "8681070181:AAFbDGIk3bKMVGRRv_tkV-k1QO-Ix_Fu7ro"
CHAT_ID = 484120010

KEYWORDS = [
    "русагро",
    "rusagro",
    "ros agro",
    "ros agro plc",
    "гк русагро",
    "группа русагро",
    "агрохолдинг русагро"
]

NEGATIVE_WORDS = [
    "суд", "иск", "штраф", "убыток", "санкции", "проверка",
    "расследование", "претензии", "долг", "банкротство",
    "падение", "снижение", "уголовное", "обыск", "арест",
    "конфликт", "спор", "жалоба", "нарушение"
]

RSS_FEEDS = [
    "https://www.kommersant.ru/RSS/news.xml",
    "https://www.vedomosti.ru/rss/news",
    "https://www.rbc.ru/v10/ajax/get-news-feed/project/rbcnews",
    "https://lenta.ru/rss",
    "https://tass.ru/rss/v2.xml",
    "https://www.interfax.ru/rss.asp",
    "https://www.agroinvestor.ru/rss/news/"
]

conn = sqlite3.connect("news.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS seen (
    link TEXT PRIMARY KEY
)
""")
conn.commit()


def send_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    response = requests.post(url, data={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    })

    if not response.ok:
        print("Ошибка отправки в Telegram:", response.text)


def is_relevant(text):
    text = text.lower()
    return any(keyword in text for keyword in KEYWORDS)


def is_negative(text):
    text = text.lower()
    return any(word in text for word in NEGATIVE_WORDS)


def already_seen(link):
    cursor.execute("SELECT 1 FROM seen WHERE link = ?", (link,))
    return cursor.fetchone() is not None


def mark_seen(link):
    cursor.execute("INSERT OR IGNORE INTO seen VALUES (?)", (link,))
    conn.commit()


def clean_html(text):
    return (
        text.replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("&", "&amp;")
    )


def check_feeds():
    for feed_url in RSS_FEEDS:
        print("Проверяю:", feed_url)

        feed = feedparser.parse(feed_url)
        source_name = feed.feed.get("title", "Источник")

        for entry in feed.entries[:20]:
            title = entry.get("title", "")
            summary = entry.get("summary", "")
            link = entry.get("link", "")

            if not link:
                continue

            if already_seen(link):
                continue

            full_text = f"{title} {summary}"

            if is_relevant(full_text):
                negative = is_negative(full_text)

                emoji = "🔴" if negative else "🔔"
                tag = "НЕГАТИВ / РИСК" if negative else "ЗНАЧИМАЯ НОВОСТЬ"

                message = f"""
{emoji} <b>{tag}</b>

<b>{clean_html(title)}</b>

Кратко:
{clean_html(summary[:700])}

📎 Источник: {clean_html(source_name)}
🔗 {link}
""".strip()

                send_message(message)
                print("Отправлено:", title)

            mark_seen(link)


def main():
    print("Агент запущен. Мониторинг Русагро каждые 60 секунд.")

    send_message("✅ Агент запущен. Начинаю мониторинг новостей по Русагро.")

    while True:
        try:
            check_feeds()
            time.sleep(60)

        except KeyboardInterrupt:
            print("Агент остановлен вручную.")
            break

        except Exception as e:
            print("Ошибка:", e)
            time.sleep(30)


if __name__ == "__main__":
    main()
