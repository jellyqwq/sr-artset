"""SR Inventory Fetcher - 数据抓取模块"""

from __future__ import annotations

import csv
import logging
import time
from http.cookies import SimpleCookie
from pathlib import Path

import requests

logging.basicConfig(
    level=logging.INFO,
    format=' %(lineno)d - %(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
log = logging


class SRClient:
    """SR道具库存API客户端"""

    API_BASE = "https://act-api-takumi.mihoyo.com/event/e20250409artset/index"
    LOGIN_URL = "https://api-takumi.mihoyo.com/common/badge/v1/login/account"

    def __init__(self, uid: str = "101613855", region: str = "prod_gf_cn"):
        self.session = requests.Session()
        self.uid = uid
        self.region = region
        self.e_hkrpg_token = ""

    def get_token(self) -> str:
        """获取认证token"""
        resp = self.session.post(
            url=self.LOGIN_URL,
            json={
                "game_biz": "hkrpg_cn",
                "lang": "zh-cn",
                "region": self.region,
                "uid": self.uid,
            },
            cookies={
                'account_mid_v2': '0pama6f1j9_mhy',
                'cookie_token_v2': 'v2_B6k-ozDKtEJzyl3gB9uIS2KDXjqXnkM2cX1QdHj1vOXHWCYuCNxHsj4_YYuJWTzV7-Hqt2S2Pc1fD0IK4s8erJYEc8wb8tv9_TLnQHqc_ID4KICck0gQah0D4t7qYc5ai1VmbfHd-IYLo24IUMwQFqU=.CAE=',
            },
            headers={
                'Accept': '*/*',
                'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
                'Connection': 'keep-alive',
                'Content-Type': 'application/json;',
                'Origin': 'https://act.mihoyo.com',
                'Referer': 'https://act.mihoyo.com/',
                'Sec-Fetch-Dest': 'empty',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'same-site',
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
            }
        )
        log.debug("cookies: %s", dict(resp.cookies))
        log.debug("headers: %s", dict(resp.headers))
        log.debug("response: %s", resp.text)

        raw = dict(resp.headers).get('Set-Cookie', '')
        cookie = SimpleCookie()
        for part in raw.split(", "):
            cookie.load(part)
        self.e_hkrpg_token = cookie['e_hkrpg_token'].value
        return self.e_hkrpg_token

    def fetch_inventory(self) -> dict:
        """获取库存信息"""
        resp = self.session.get(
            self.API_BASE,
            params={
                "channel": "0",
                "lang": "zh-cn",
                "badge_uid": self.uid,
                "badge_region": self.region,
                "game_biz": "hkrpg_cn",
            },
            cookies={'e_hkrpg_token': self.e_hkrpg_token},
            headers={
                'accept': 'application/json, text/plain, */*',
                'accept-language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
                'origin': 'https://act.mihoyo.com',
                'priority': 'u=1, i',
                'referer': 'https://act.mihoyo.com/',
                'sec-ch-ua': '"Google Chrome";v="135", "Not-A.Brand";v="8", "Chromium";v="135"',
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"macOS"',
                'sec-fetch-dest': 'empty',
                'sec-fetch-mode': 'cors',
                'sec-fetch-site': 'same-site',
                'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
                'x-rpc-device_fp': '38d809707da11',
                'x-rpc-device_id': 'c5234d93-8c75-41c7-acbf-0951fa7d671c',
                'x-rpc-lang': 'zh-cn',
                'x-rpc-platform': '4',
            },
            timeout=10
        )
        log.debug("request headers: %s", resp.request.headers)
        log.debug("cookies: %s", resp.cookies)
        log.debug("response: %s", resp.text)

        data = resp.json()
        inv = data.get("data", {}).get("inventory_info", {})
        return {
            "timestamp": int(time.time()),
            "first_stage_left": inv.get("first_stage_left", 0),
            "second_stage_left": inv.get("second_stage_left", 0),
            "second_stage_extra_left": inv.get("second_stage_extra_left", 0),
            "share_draw_left": inv.get("share_draw_left", 0),
        }

    def save_inventory(self, info: dict, filename: str | Path = "data/inventory_log.csv") -> None:
        """保存库存信息到CSV"""
        path = Path(filename)
        file_exists = path.is_file()
        with open(path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=info.keys())
            if not file_exists:
                writer.writeheader()
            writer.writerow(info)

    def run(self, interval: int = 20) -> None:
        """定时抓取"""
        while True:
            try:
                self.get_token()
                info = self.fetch_inventory()
                self.save_inventory(info)
                log.info("[%d] 记录成功: %s", info['timestamp'], info)
            except KeyboardInterrupt:
                log.info("人工中断")
                break
            except Exception as e:
                log.error("[错误] %d 请求或保存失败: %s", int(time.time()), e)
            time.sleep(interval)


if __name__ == "__main__":
    SRClient().run()