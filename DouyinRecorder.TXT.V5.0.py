import os
import json
import asyncio
import subprocess
import re
import sys
import random  # 导入 random 模块
import string
from datetime import datetime
import httpx

# 插件安装 pip install httpx -i https://pypi.tuna.tsinghua.edu.cn/simple
# 插件安装 pip install asyncio -i https://pypi.tuna.tsinghua.edu.cn/simple
# 插件安装 pip install beautifulsoup4 -i https://pypi.tuna.tsinghua.edu.cn/simple
# 插件安装 pip install lxml -i https://pypi.tuna.tsinghua.edu.cn/simple
# 打包： pip install pyinstaller -i https://pypi.tuna.tsinghua.edu.cn/simple
# 打包命令 pyinstaller --onefile --name DouyinRecorder.TXT.V3.7 DouyinRecorder.TXT.V3.7.py
# 批量安装 pip install httpx beautifulsoup4 lxml pyinstaller -i https://pypi.tuna.tsinghua.edu.cn/simple

VERSION = "TXT.V3.3"  # 版本号


class LiveRecorder:
    def __init__(self):
        # 关闭自动解压缩，避免响应体自动解码失败，手动处理解压
        self.client = httpx.AsyncClient(
            headers={"accept-encoding": "identity"}
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()

    async def request(self, method, url, headers=None, params=None):
        response = await self.client.request(method, url, headers=headers, params=params)
        print(f"---请求状态码: {response.status_code}")  # 打印请求状态码
        return response


class Douyin(LiveRecorder):
    def __init__(self, live_id):
        super().__init__()
        self.id = live_id
        self.anchor_name = None
        self.cookies = None
        self.msToken = self.generate_msToken()
        print(f"---生成的 msToken: {self.msToken}")
        self.user_agents = self.load_user_agents()

    def generate_msToken(self, length=107):
        characters = string.ascii_letters + string.digits
        return ''.join(random.choice(characters) for _ in range(length))

    def load_user_agents(self):
        """从 user-agent.txt 文件中加载 User-Agent 列表"""
        if not os.path.exists('user-agent.txt'):
            print("---错误：文件 user-agent.txt 不存在")
            sys.exit(1)

        with open('user-agent.txt', 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]

    def parse_browser_info(self, ua: str):
        # 从 user-agent 字符串中解析 browser_name 和 browser_version
        edge_match = re.search(r'Edg/([\d\.]+)', ua)
        if edge_match:
            return "Edge", edge_match.group(1)
        chrome_match = re.search(r'Chrome/([\d\.]+)', ua)
        if chrome_match:
            return "Chrome", chrome_match.group(1)
        return "Chrome", "116.0.5845.97"  # 默认浏览器版本，保证接口兼容

    async def run(self):
        while True:
            try:
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                print(f"\n---当前时间: {current_time}  版本号: {VERSION}\n")
                print(f"---正在检查直播间 ID: {self.id}")

                if not self.is_cookie_valid():
                    print("---Cookie 无效，正在获取新的 Cookie...")
                    await self.get_cookie()
                else:
                    print("---经检测 Cookie 有效")
                    print(f"---当前 Cookie 内容: {self.cookies}")

                await self.check_live_status()
                await asyncio.sleep(30)
            except Exception as e:
                print(f"---运行过程中发生错误: {e}")
                await asyncio.sleep(30)

    async def check_live_status(self):
        max_retries = 3
        for attempt in range(max_retries):
            print(f"---尝试第 {attempt + 1}/{max_retries} 次检查直播状态...")

            user_agent = random.choice(self.user_agents)  # 随机选择 User-Agent
            print(f"---选择的 User-Agent: {user_agent}")  # 打印选择的 User-Agent

            browser_name, browser_version = self.parse_browser_info(user_agent)

            url = (
                f'https://live.douyin.com/webcast/room/web/enter/'
                f'?aid=6383'
                f'&app_name=douyin_web'
                f'&live_id=1'
                f'&device_platform=web'
                f'&language=zh-CN'
                f'&enter_from=page_refresh'
                f'&cookie_enabled=true'
                f'&screen_width='
                f'&screen_height='
                f'&browser_language=zh-CN'
                f'&browser_platform=Win32'
                f'&browser_name={browser_name}'
                f'&browser_version={browser_version}'
                f'&web_rid={self.id}'
                f'&msToken={self.msToken}'
            )
            print(f"---请求 URL: {url}")

            headers = {
                "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                # 关闭自动压缩，保持和客户端一样的accept-encoding
                "accept-encoding": "identity",
                "accept-language": "zh-CN,zh;q=0.9",
                "sec-ch-ua": '"Not?A_Brand";v="99", "Chromium";v="130"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "sec-fetch-dest": "document",
                "sec-fetch-mode": "navigate",
                "sec-fetch-site": "none",
                "sec-fetch-user": "?1",
                "upgrade-insecure-requests": "1",
                "user-agent": user_agent,
            }

            if self.cookies:
                headers["cookie"] = self.cookies  # 使用完整 cookie，保持原始完整cookie不变

            # 打印请求信息：Cookie 前50字符，UA，Headers，URL
            cookie_print = (self.cookies[:50] + '...') if self.cookies and len(self.cookies) > 50 else self.cookies
            print(f"---请求 Cookie（前50字符）: {cookie_print}")
            print(f"---请求 User-Agent: {user_agent}")
            print(f"---请求 Headers: {headers}")
            print(f"---请求 URL: {url}")

            print("---正在发送请求...")
            response = await self.request("GET", url, headers=headers)

            if response.status_code != 200:
                print(f"---请求失败，状态码: {response.status_code}，尝试重新获取 Cookie")
                await self.get_cookie()
                self.msToken = self.generate_msToken()
                print(f"---重新生成的 msToken: {self.msToken}")
                continue

            # 修改部分：手动解码响应内容，避免 decode 错误
            try:
                response_text = response.content.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    response_text = response.content.decode('gbk')
                except Exception:
                    response_text = ''
            response_text_print = (response_text[:50] + '...') if response_text and len(response_text) > 50 else response_text
            print(f"---响应内容（前50字符）: {response_text_print}")

            if not response_text.strip():
                print("---响应内容为空，可能是请求失败或服务器返回无效数据，尝试重新随机选择 User-Agent...")
                continue

            try:
                data = json.loads(response_text)
            except json.JSONDecodeError:
                print("---JSON 解析失败，响应内容可能不是有效的 JSON 数据")
                continue

            if data.get("status_code") != 0:
                print(f"---API 返回错误: {data.get('status_code')}")
                continue

            if 'data' not in data or 'data' not in data['data'] or not data['data']['data']:
                print("---响应数据中缺少 'data' 字段或 'data' 字段为空")
                continue

            status = data['data']['data'][0].get('status', None)
            status_str = data['data']['data'][0].get('status_str', None)

            if 'user' in data['data']:
                sec_uid = data['data']['user'].get('sec_uid', '未知')
                nickname = data['data']['user'].get('nickname', '未知')
            else:
                sec_uid = '未知'
                nickname = '未知'

            print(f"---主播昵称: {nickname}")
            print(f"---主播 sec_uid: {sec_uid}")

            if status == 2 or status_str == "2":
                print("---直播状态: 正在直播中")
                hls_pull_url_map = data['data']['data'][0].get('stream_url', {}).get('hls_pull_url_map', {})
                hls_pull_url = hls_pull_url_map.get('FULL_HD1')
                if hls_pull_url:
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    self.anchor_name = f'{self.sanitize_filename(nickname)}.{timestamp}.{self.id}.{sec_uid}'
                    print(f"---开始录制直播: {self.anchor_name}")
                    await self.record_stream(hls_pull_url)
                else:
                    print("---未找到 FULL_HD1 m3u8 地址，无法开始录制...")
            elif status == 4 or status_str == "4":
                print("---直播状态: 未开播")
            else:
                print(f"---未知直播状态: status={status}, status_str={status_str}")

            break

    async def get_cookie(self):
        # 不使用 cookie.txt 文件，动态获取
        max_retries = 100
        for attempt in range(max_retries):
            print(f"---正在获取动态 cookie，尝试 {attempt + 1}/{max_retries}...")

            # 从 user-agent.txt 文件中随机选择 User-Agent
            user_agent = random.choice(self.user_agents)
            print(f"---获取 Cookie 时使用的 User-Agent: {user_agent}")

            url = f"https://live.douyin.com/{self.id}"
            headers = {
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Referer": "https://live.douyin.com/",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                # 关闭自动压缩，保持一致
                "Accept-Encoding": "identity",
            }
            # 打印获取cookie请求信息
            print(f"---获取 Cookie 请求 URL: {url}")
            print(f"---获取 Cookie 请求 Headers: {headers}")

            try:
                response = await self.client.get(url, headers=headers)
                print(f"---请求状态码: {response.status_code}")
            except Exception as e:
                print(f"---请求异常: {e}，马上重试...")
                continue  # 立即重试

            if response.status_code != 200:
                print(f"---获取 cookie 失败，状态码: {response.status_code}，马上重试...")
                continue  # 立即重试

            # 保留完整 cookie，完整性不做删减
            cookie_list = []
            for cookie in self.client.cookies.jar:
                cookie_list.append(f"{cookie.name}={cookie.value}")
            self.cookies = '; '.join(cookie_list)

            cookie_print = (self.cookies[:50] + '...') if self.cookies and len(self.cookies) > 50 else self.cookies
            print(f"---获取到的 Cookie（前50字符）: {cookie_print}")

            if self.is_cookie_valid():
                print("---获取到有效的 cookie")
                print(f"---完整 Cookie 内容: {self.cookies}")
                return
            else:
                print("---未获取到关键 cookie，马上重试...")

        print("---无法获取有效的 cookie，程序退出")
        sys.exit(1)

    def is_cookie_valid(self):
        # 判断 cookie 是否包含关键字段，确保是完整 cookie
        if not self.cookies:
            return False
        return "ttwid" in self.cookies

    async def record_stream(self, hls_pull_url):
        filename = f"{self.anchor_name}.ts"
        command = ['ffmpeg', '-i', hls_pull_url, '-c', 'copy', '-f', 'mpegts', filename]

        try:
            print(f"---正在录制到文件: {filename}")
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                       encoding='utf-8')
        except FileNotFoundError:
            print("---错误：未找到 ffmpeg，请确保已安装 ffmpeg 并添加到系统 PATH 中。")
            return

        for line in iter(process.stderr.readline, ''):
            if line:
                print(line.strip())
            else:
                break

        process.wait()

        if process.returncode == 0:
            print(f"---录制完成: {filename}")
        else:
            print("---录制过程中发生错误")

        print("---录制完成或录制错误，重新开始...")
        await asyncio.sleep(5)

    @staticmethod
    def sanitize_filename(name):
        name = re.sub(r'[\\/:*?"<>|]', '', name)
        name = re.sub(r'[\U00010000-\U0010FFFF]', '', name)
        name = re.sub(r'\s+', ' ', name).strip()
        return name


def get_live_id_from_file():
    file_path = "ID.txt"

    if not os.path.exists(file_path):
        print(f"---错误：文件 {file_path} 不存在！请创建 ID.txt 并填入直播间 ID。")
        return None

    with open(file_path, "r", encoding="utf-8") as f:
        live_ids = [line.strip() for line in f if line.strip()]

    if not live_ids:
        print(f"---错误：文件 {file_path} 为空，请填写直播间 ID。")
        return None

    return live_ids


async def main():
    live_ids = get_live_id_from_file()
    if live_ids:
        print(f"---读取到直播间 ID: {live_ids}")
        for live_id in live_ids:
            print(f"---正在处理直播间 ID: {live_id}")
            async with Douyin(live_id) as douyin:
                await douyin.run()
    else:
        print("---未读取到有效的直播间 ID，程序退出")


if __name__ == '__main__':
    asyncio.run(main())
