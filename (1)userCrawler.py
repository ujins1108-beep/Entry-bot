#  *중요*
#  이 파일은 엔트리에서 실제 활동하는 유저들을 모으는 용도로,
#  시간이 지나 유저 수집이 잘 되지 않는다면,
#  (2)userCrawler를 사용해주세요(권장)
#  꼬리물기 형식으로 이론상 수집 속도가 일정합니다.

from Python.Entry.dbManagement import init_db, upsert_user, get_connection
from collections import deque
import time
import requests
import re

init_db()

count = set()

url = "https://playentry.org/graphql"

seen_IDs = deque(maxlen=1000)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Origin": "https://playentry.org",
    "Referer": "https://playentry.org"
})

entrystory_payload = {
    "query": """
    query SELECT_ENTRYSTORY {
        discussList(category: "free", pageParam: {display: 10, sort: "created"}) {
            list {
                id
                user {
                    id
                    nickname
                }
            }
        }
    }
    """
}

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
while True:
    try:
        response_main = session.post(url, json=entrystory_payload)
        data = response_main.json()
        posts = ((data.get("data") or {}).get("discussList") or {}).get("list") or []
        
        for post in reversed(posts):
            if post["id"] in seen_IDs:
                continue


            if len(count) >= 2: #만일 카운트가 2개가 넘는다면

                for counted_user in list(count): #count에서 id를 먼저 추출

                    for follower in crawl_followers(counted_user): # 추출한 id를 기반으로 팔로워를 찾기
                        if follower.get("user") is not None:
                            upsert_user(follower["user"]["id"], follower["user"]["nickname"]) #찾은 팔로워를 db에 추가

                    for following in crawl_followings(counted_user): # 추출한 id를 기반으로 팔로워를 찾기
                        if following.get("follow") is not None:
                            upsert_user(following["follow"]["id"], following["follow"]["nickname"]) #찾은 팔로워를 db에 추가

                    count.remove(counted_user) #except로 빠졌을때 다시 실행되게

                    time.sleep(0.5) # 조금만 기다렸다가 실행

                count.clear() #팔로워 확인 후 다시 카운트 초기화
        
            seen_IDs.append(post["id"])

            if not post.get("user"):
                continue

            upsert_user(post["user"]["id"], post["user"]["nickname"])

            count.add(post["user"]["id"]) #누구를 봤는지 id 저장

            print(f'{get_total_users():,}명')
    except Exception as e:
        try:
            refresh_csrf_token()
        except:
            pass

        print("오류가 발생했습니다",e)
        print("10초 뒤 다시시작")

    time.sleep(10)



