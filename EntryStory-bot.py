import requests
import re
import time
from dbManagement import find_user_by_nickname
from dotenv import load_dotenv
import os

load_dotenv()

seen_IDs = set()
is_first_run = True

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Origin": "https://playentry.org",
    "Referer": "https://playentry.org"
})

res_for_csrfToken = session.get("https://playentry.org")
csrf_token = re.search(r'"csrfToken"\s*:\s*"([^"]+)"', res_for_csrfToken.text).group(1)

session.headers.update({
    "Content-Type": "application/json",
    "csrf-token": csrf_token
})

url = "https://playentry.org/graphql"

login_payload = {
    "query": """
    mutation SIGNIN_BY_USERNAME($username: String!, $password: String!, $rememberme: Boolean) {
        signinByUsername(username: $username, password: $password, rememberme: $rememberme) {
            id
            nickname
        }
    }
    """,
    "variables": {
        "username": os.getenv("bot_id"),
        "password": os.getenv("bot_password"),
        "rememberme": True
    }
}

entrystory_payload = {
    "query": """
    query SELECT_ENTRYSTORY {
        discussList(category: "free", pageParam: {display: 10, sort: "created"}) {
            list {
                id
                content
            }
        }
    }
    """
}

response_login = session.post(url, json=login_payload)
res_for_xToken = session.get("https://playentry.org")
xToken = re.search(r'"xToken"\s*:\s*"([^"]+)"', res_for_xToken.text).group(1)

session.headers.update({
    "x-token": xToken
})

def create_comment(comment_content):
    comment_payload = {
        "query": """
        mutation CREATE_COMMENT($content: String, $target: String, $targetSubject: String, $targetType: String) {
            createComment(content: $content, target: $target, targetSubject: $targetSubject, targetType: $targetType) {
                comment {
                    id
                }  
            }
        }
        """,
        "variables": {
            "content": comment_content,
            "target": post["id"],
            "targetSubject": "discuss",
            "targetType": "individual"
        }
    }

    session.post(url, json=comment_payload)

while True:
    try:
        response_main = session.post(url, json=entrystory_payload)
        data = response_main.json()
        posts = data["data"]["discussList"]["list"]
        
        if is_first_run:
            for post in posts:
                seen_IDs.add(post["id"])
        
            is_first_run = False
            time.sleep(5)
            continue
        
        for post in reversed(posts):
            if post["id"] in seen_IDs:
                continue
        
            seen_IDs.add(post["id"])
        
            if post["content"].startswith("IGN봇"):
                print("명령어 감지")
        
                body = post["content"][4:].strip()
        
                parts = body.split(maxsplit = 1)

                if len(parts) < 2:
                    create_comment("명령어 형식이 틀립니다")
                    continue
                
                command = parts[0]
                argument = parts[1]
        
                if command in ("유저찾기", "엔이러찾기"):
                    user_searching_result = find_user_by_nickname(argument)

                    if user_searching_result == None:
                        create_comment("아사람을 찾을 수 없습니다")
                    else:
                        create_comment(f'{argument}님(https://playentry.org/profile/{user_searching_result["user_id"]}) ')
    except Exception as e:
        print("오류가 발생했습니다",e)
        print("15초 뒤 다시시작")

    time.sleep(15)

#커뮤니티 가이드라인로 인하여 작동 일시정지
