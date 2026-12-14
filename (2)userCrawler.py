from Python.Entry.dbManagement import init_db, upsert_user, get_connection, get_random_user
from collections import deque
import time
import requests
import re
import random

init_db()

url = "https://playentry.org/graphql"

seen_IDs = deque(maxlen=100)

search_id = get_random_user()["user_id"]

user_data_buffer = []

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Origin": "https://playentry.org",
    "Referer": "https://playentry.org"
})

def get_total_users():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        return cursor.fetchone()[0]
    finally:
        conn.close()

def refresh_csrf_token():
    res_for_csrfToken = session.get("https://playentry.org")
    csrf_token = re.search(r'"csrfToken"\s*:\s*"([^"]+)"', res_for_csrfToken.text).group(1)

    session.headers.update({
        "Content-Type": "application/json",
        "csrf-token": csrf_token
    })


refresh_csrf_token()

def crawl_followers(id):
    followers_info_payload = {
        "query": """
        query SELECT_FOLLOWERS($user: String, $pageParam: PageParam) {
            followers(user: $user, pageParam: $pageParam) {
                list {
                    user {
                        id
                        nickname
                    }
                }
            }
        }
        """,
        "variables": {
            "user": id,
            "pageParam": {"display": 150}
        }
    }
    res = session.post(url, json=followers_info_payload).json()
    return ((res.get("data") or {}).get("followers") or {}).get("list") or []

def crawl_followings(id):
    followings_info_payload = {
        "query": """
        query SELECT_FOLLOWING($user: String, $pageParam: PageParam) {
            followings(user: $user, pageParam: $pageParam) {
                list {
                    follow {
                        id
                        nickname
                    }
                }
            }
        }
        """,
        "variables": {
            "user": id,
            "pageParam": {"display": 150}
        }
    }

    res = session.post(url, json=followings_info_payload).json()
    return ((res.get("data") or {}).get("followings") or {}).get("list") or []

print("작동 시작")

while True:
    try:
        search_id = get_random_user()["user_id"]

        for _ in range(10):
            seen_IDs.append(search_id)
            ids = []

            for following in crawl_followings(search_id):

                if following.get("follow") is not None:
                    user_data_buffer.append((following["follow"]["id"], following["follow"]["nickname"]))

                    if following["follow"]["id"] not in seen_IDs:
                        ids.append(following["follow"]["id"])

            for follower in crawl_followers(search_id):

                if follower.get("user") is not None:
                    user_data_buffer.append((follower["user"]["id"], follower["user"]["nickname"]))

                    if follower["user"]["id"] not in seen_IDs:
                        ids.append(follower["user"]["id"])

            if len(user_data_buffer) >= 1000:
                upsert_user(user_data_buffer)
                user_data_buffer.clear()

            if ids:                     
                search_id = random.choice(ids)
            else:
                search_id = get_random_user()["user_id"]

            time.sleep(random.uniform(1, 1.5))

    except Exception as e:
        try:
            refresh_csrf_token()
        except:
            pass

        print("오류가 발생했습니다",e)
        print("10초 뒤 다시시작")

    time.sleep(20)



