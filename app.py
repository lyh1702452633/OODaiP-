import eventlet
eventlet.monkey_patch()

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room
from openai import OpenAI
import json
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'oodaip_secret_key_2024'
socketio = SocketIO(app, async_mode='eventlet')

# 配置 OpenAI 客户端
client = OpenAI(
    api_key="sk-hxwqgpvpkflrmkyqylpufsepjlugrcvoohptlrcnmgcuhweb",
    base_url="https://api.siliconflow.cn/v1"
)

# 加载配置
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"servers": []}

@app.route('/')
def index():
    return redirect(url_for('login_page'))

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'GET':
        config = load_config()
        return render_template('login.html', servers=config.get('servers', []))
    
    data = request.get_json(silent=True) or request.form
    nickname = data.get('nickname')
    password = data.get('password')
    
    if not nickname:
        return jsonify({'status': 'error', 'message': '请输入昵称'})
    
    if password != '123456':
        return jsonify({'status': 'error', 'message': '密码错误 (默认: 123456)'})
        
    session['nickname'] = nickname
    return jsonify({'status': 'success', 'redirect': '/chat'})

@app.route('/chat')
def chat():
    if 'nickname' not in session:
        return redirect(url_for('login_page'))
    return render_template('chat.html', nickname=session['nickname'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_page'))

# WebSocket 事件处理
@socketio.on('join')
def on_join(data):
    nickname = session.get('nickname', '匿名用户')
    room = 'public_chat'
    join_room(room)
    emit('sys_message', {'message': f'欢迎 {nickname} 加入聊天室'}, room=room)

def generate_ai_response(prompt, nickname, room):
    """后台生成AI响应并流式发送"""
    try:
        # 发送开始信号
        socketio.emit('ai_start', {'nickname': '成小理'}, room=room)
        
        full_response = ""
        # 尝试修正模型名称，常见错误是多了 -Instruct 后缀或大小写不匹配
        # 硅基流动的模型名称通常需要完整的厂商前缀
        stream = client.chat.completions.create(
            model="Qwen/Qwen2.5-7B-Instruct", # 修正为标准的厂商/模型格式
            messages=[
                {"role": "system", "content": "你是成小理，一个智能AI助手。"},
                {"role": "user", "content": prompt}
            ],
            stream=True
        )

        for chunk in stream:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_response += content
                socketio.emit('ai_chunk', {'content': content}, room=room)
                eventlet.sleep(0) # 让出控制权

        socketio.emit('ai_done', {}, room=room)
        
    except Exception as e:
        print(f"AI Error: {e}")
        socketio.emit('receive_message', {
            'username': '成小理',
            'message': '抱歉，我因为网络原因掉线了...',
            'avatar': '🤖',
            'type': 'system_reply'
        }, room=room)

import requests
import random

@socketio.on('send_message')
def handle_message(data):
    nickname = session.get('nickname', '匿名用户')
    msg = data.get('message', '')
    room = 'public_chat'
    
    if not msg.strip():
        return

    # 发送用户消息
    emit('receive_message', {
        'username': nickname,
        'message': msg,
        'avatar': nickname[0],
        'type': 'user'
    }, room=room)
    
    # AI 触发逻辑
    if '@成小理' in msg:
        prompt = msg.replace('@成小理', '').strip()
        if not prompt:
            prompt = "你好"
        socketio.start_background_task(generate_ai_response, prompt, nickname, room)
        return 

    # 电影解析功能
    if msg.startswith('@电影'):
        video_url = msg.replace('@电影', '').strip()
        if video_url:
            # 构建 iframe HTML
            iframe_html = f'''
            <div class="video-container">
                <div class="video-title">🎬 视频分享</div>
                <iframe src="https://jx.m3u8.tv/jiexi/?url={video_url}" 
                        width="100%" height="100%" 
                        frameborder="0" 
                        allowfullscreen>
                </iframe>
            </div>
            '''
            emit('receive_message', {
                'username': nickname,
                'message': iframe_html,
                'avatar': nickname[0],
                'type': 'user', # 作为用户消息发送，但内容包含HTML
                'is_html': True # 标记为HTML内容
            }, room=room)
            return
        else:
            # 提示用户输入链接
            emit('receive_message', {
                'username': '系统提示',
                'message': '请在 @电影 后面加上视频链接哦~',
                'avatar': '⚠️',
                'type': 'system_reply'
            }, room=room)
            return

    # 音乐功能
    if '@音乐一下' in msg:
        def fetch_music():
            try:
                # 发送"正在搜索"的提示
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': '🎵 正在为您播放精选音乐...',
                    'type': 'system_reply',
                    'avatar': '🎵'
                }, room=room)
                
                # 关键修复摘要：
                # 1. 字段名修复: nickname -> username
                # 2. 音乐源替换: 网易云 -> SoundHelix (稳定测试源)
                
                # 修复后的代码缩进示例
                # 使用 SoundHelix 的测试音频，确保 100% 可播放
                # 注意：由于版权原因，这里使用公共版权音乐作为演示
                music_list = [
                    {"name": "Dreaming of You", "singer": "SoundHelix", "cover": "https://via.placeholder.com/150/1f3a93/ffffff?text=Dream", "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"},
                    {"name": "Hidden Blues", "singer": "SoundHelix", "cover": "https://via.placeholder.com/150/e74c3c/ffffff?text=Blues", "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3"},
                    {"name": "Moose", "singer": "SoundHelix", "cover": "https://via.placeholder.com/150/2ecc71/ffffff?text=Moose", "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-3.mp3"},
                    {"name": "Pianoboy (Demo)", "singer": "SoundHelix", "cover": "https://via.placeholder.com/150/9b59b6/ffffff?text=Piano", "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-4.mp3"},
                    {"name": "Adventure", "singer": "SoundHelix", "cover": "https://via.placeholder.com/150/f1c40f/ffffff?text=Adv", "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-8.mp3"}
                ]
                
                music_data = random.choice(music_list)
                
                # 构建音乐卡片 HTML
                music_html = f'''
                <div class="music-card">
                    <img src="{music_data['cover']}" class="music-cover" onerror="this.src='https://via.placeholder.com/80?text=Music'">
                    <div class="music-info">
                        <div class="music-name" title="{music_data['name']}">{music_data['name']}</div>
                        <div class="music-singer" title="{music_data['singer']}">{music_data['singer']}</div>
                        <audio controls src="{music_data['url']}" class="music-player" referrerpolicy="no-referrer"></audio>
                    </div>
                </div>
                '''
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': music_html,
                    'type': 'system_reply',
                    'avatar': '🎵',
                    'is_html': True
                }, room=room)

            except Exception as e:
                print(f"Music Error: {e}")
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': '😢 音乐播放失败，请重试。',
                    'type': 'system_reply',
                    'avatar': '🤖'
                }, room=room)

        # 异步执行，避免阻塞
        socketio.start_background_task(fetch_music)
        return

    # 天气功能
    if msg.startswith('@天气'):
        city_name = msg.replace('@天气', '').strip()
        if not city_name:
            emit('receive_message', {
                'username': '小助手',
                'message': '请输入城市名称，例如：@天气 上海',
                'avatar': '☀️',
                'type': 'system_reply'
            }, room=room)
            return

        def fetch_weather(city, target_room):
            try:
                # OpenWeather API 配置
                api_key = "db072285753f0270f3a25d45a3c1c7ce"
                base_url = "http://api.openweathermap.org/data/2.5/weather"
                params = {
                    "q": city,
                    "appid": api_key,
                    "units": "metric", # 摄氏度
                    "lang": "zh_cn"    # 中文描述
                }
                
                # 发送请求
                response = requests.get(base_url, params=params, timeout=10)
                data = response.json()
                
                if response.status_code == 200:
                    weather_desc = data['weather'][0]['description']
                    temp = data['main']['temp']
                    humidity = data['main']['humidity']
                    feels_like = data['main']['feels_like']
                    
                    reply_msg = f"🏙️ {city} 天气实况：\n☁️ 状况：{weather_desc}\n🌡️ 温度：{temp}°C (体感 {feels_like}°C)\n💧 湿度：{humidity}%"
                    
                    socketio.emit('receive_message', {
                        'username': '小助手',
                        'message': reply_msg,
                        'avatar': '☀️',
                        'type': 'system_reply'
                    }, room=target_room)
                elif response.status_code == 404:
                     socketio.emit('receive_message', {
                        'username': '小助手',
                        'message': f'未找到城市"{city}"，请尝试使用拼音 (e.g., @天气 Shanghai)。',
                        'avatar': '☀️',
                        'type': 'system_reply'
                    }, room=target_room)
                else:
                    print(f"Weather API Error: {data}")
                    socketio.emit('receive_message', {
                        'username': '小助手',
                        'message': '获取天气信息失败，请稍后再试。',
                        'avatar': '☀️',
                        'type': 'system_reply'
                    }, room=target_room)
            except Exception as e:
                print(f"Weather Network Error: {e}")
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': '天气服务暂时不可用 (网络错误)。',
                    'avatar': '☀️',
                    'type': 'system_reply'
                }, room=target_room)
        
        # 优化后的调用方式
        socketio.start_background_task(fetch_weather, city_name, room)
        return

    # 新闻功能
    if msg == '@新闻':
        def fetch_news(target_room):
            try:
                # 发送"正在获取"的提示
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': '📰 正在获取最新热点新闻...',
                    'avatar': '📰',
                    'type': 'system_reply'
                }, room=target_room)

                api_url = "https://v2.xxapi.cn/api/baiduhot"
                response = requests.get(api_url, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('code') == 200 and data.get('data'):
                        news_list = data['data'][:10] # 取前10条
                        
                        # 构建新闻列表 HTML
                        news_html = '<div class="news-container"><h3>🔥 百度热搜榜</h3><ol class="news-list">'
                        for item in news_list:
                            title = item.get('title', '无标题')
                            url = item.get('url', '#')
                            hot = item.get('hot', '')
                            news_html += f'<li><a href="{url}" target="_blank">{title}</a> <span class="news-hot">({hot})</span></li>'
                        news_html += '</ol></div>'

                        socketio.emit('receive_message', {
                            'username': '小助手',
                            'message': news_html,
                            'avatar': '📰',
                            'type': 'system_reply',
                            'is_html': True
                        }, room=target_room)
                    else:
                         raise Exception("API返回数据格式异常")
                else:
                    raise Exception(f"API请求失败: {response.status_code}")

            except Exception as e:
                print(f"News Error: {e}")
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': '😢 获取新闻失败，请稍后再试。',
                    'avatar': '📰',
                    'type': 'system_reply'
                }, room=target_room)

        socketio.start_background_task(fetch_news, room)
        return

    # 视频功能
    if msg == '@视频':
        def fetch_video(target_room):
            try:
                # 发送"正在获取"的提示
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': '🎥 正在为您寻找精彩视频...',
                    'avatar': '🎥',
                    'type': 'system_reply'
                }, room=target_room)

                api_url = "https://v2.xxapi.cn/api/meinv"
                response = requests.get(api_url, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('code') == 200 and data.get('data'):
                        video_url = data['data']
                        
                        # 构建视频 HTML
                        video_html = f'''
                        <div class="video-container">
                            <div class="video-title">🎬 精彩视频</div>
                            <video width="100%" height="100%" controls autoplay name="media" style="background:black;">
                                <source src="{video_url}" type="video/mp4">
                                您的浏览器不支持 video 标签。
                            </video>
                        </div>
                        '''

                        socketio.emit('receive_message', {
                            'username': '小助手',
                            'message': video_html,
                            'avatar': '🎥',
                            'type': 'system_reply',
                            'is_html': True
                        }, room=target_room)
                    else:
                         raise Exception("API返回数据格式异常")
                else:
                    raise Exception(f"API请求失败: {response.status_code}")

            except Exception as e:
                print(f"Video Error: {e}")
                socketio.emit('receive_message', {
                    'username': '小助手',
                    'message': '😢 获取视频失败，请稍后再试。',
                    'avatar': '🎥',
                    'type': 'system_reply'
                }, room=target_room)

        socketio.start_background_task(fetch_video, room)
        return


if __name__ == '__main__':
    # 自动创建必要的目录
    if not os.path.exists('static/js'):
        os.makedirs('static/js')
    
    # 获取并打印局域网IP，方便分享
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        host_ip = s.getsockname()[0]
        s.close()
        print(f"\n{'='*40}")
        print(f"🚀 服务器已启动！")
        print(f"👉 本机访问: http://127.0.0.1:5000")
        print(f"👉 局域网访问: http://{host_ip}:5000 (邀请同一WiFi下的朋友)")
        print(f"{'='*40}\n")
    except:
        print("服务器启动中... 请访问 http://127.0.0.1:5000")

    socketio.run(app, host='0.0.0.0', port=5000, debug=True)