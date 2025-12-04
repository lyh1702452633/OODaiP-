$(document).ready(function() {
    // Login Logic
    $('#loginForm').on('submit', function(e) {
        e.preventDefault();
        const nickname = $('#nickname').val();
        const password = $('#password').val();
        
        $.ajax({
            url: '/login',
            type: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({nickname: nickname, password: password}),
            success: function(res) {
                if(res.status === 'success') {
                    window.location.href = res.redirect;
                } else {
                    alert(res.message || '登录失败');
                }
            },
            error: function(xhr, status, error) {
                console.error("Login error:", error);
                alert('登录请求失败，请检查服务器是否运行');
            }
        });
    });

    // Chat Logic
    if (location.pathname === '/chat') {
        const socket = io();
        const user = $('#currentUser').val();
        const room = 'public_room';

        // Connect
        socket.on('connect', () => socket.emit('join', {username: user, room: room}));
        
        // System Msg
        socket.on('system_message', data => {
            $('#messages').append(`<div class="message system"><div class="content">${data.msg}</div></div>`);
            scrollToBottom();
        });

        // Receive User Msg
        socket.on('receive_message', data => {
            const isSelf = data.username === user;
            const allowHtml = data.is_html === true;
            appendMessage(data.username, data.message, data.avatar, isSelf, allowHtml);
        });

        // AI Streaming Logic
        let currentAiMsgDiv = null;

        socket.on('ai_start', data => {
            // 创建一个新的 AI 消息气泡
            const html = `
                <div class="message system_reply ai-message-streaming">
                    <div class="nickname">${data.nickname}</div>
                    <div class="content"></div>
                </div>
            `;
            $('#messages').append(html);
            currentAiMsgDiv = $('#messages').children().last().find('.content');
            scrollToBottom();
        });

        socket.on('ai_chunk', data => {
            if (currentAiMsgDiv) {
                // 将换行符转换为 <br> (简单处理)
                let text = data.content.replace(/\n/g, '<br>');
                currentAiMsgDiv.append(text);
                scrollToBottom();
            }
        });

        socket.on('ai_done', data => {
            if (currentAiMsgDiv) {
                currentAiMsgDiv.parent().removeClass('ai-message-streaming');
                currentAiMsgDiv = null;
            }
        });

        window.sendMessage = function() {
            const msgInput = $('#msgInput');
            const msg = msgInput.val().trim();
            if(!msg) return;

            // 统一发送给后端，由后端判断是否是特殊指令
            socket.emit('send_message', {username: user, message: msg, room: room, avatar: user[0]});
            msgInput.val('');
        };
        
        window.insertEmoji = function(e) {
            $('#msgInput').val($('#msgInput').val() + e);
            $('#emojiPicker').hide();
        }

        // --- AI Logic ---
        function triggerAI(userMsg) {
            // 延迟 0.1s (100ms) 后再开始 AI 回复流程
            setTimeout(() => {
                startAIResponse(userMsg);
            }, 100);
        }

        function startAIResponse(userMsg) {
            // 创建一个临时的 AI 消息气泡
            const aiAvatar = "🤖";
            const msgId = "ai-msg-" + Date.now();
            
            const html = `
                <div class="message">
                    <div class="avatar">${aiAvatar}</div>
                    <div class="content-wrapper">
                        <div class="username">成小理 (AI)</div>
                        <div class="content" id="${msgId}">Thinking...</div>
                    </div>
                </div>
            `;
            $('#messages').append(html);
            scrollToBottom();

            const contentDiv = $(`#${msgId}`);
            contentDiv.text(''); // 清空 "Thinking..."

            // 建立 SSE 连接
            const eventSource = new EventSource(`/api/chat_ai?message=${encodeURIComponent(userMsg)}`);

            eventSource.onmessage = function(event) {
                if (event.data === "[DONE]") {
                    eventSource.close();
                    return;
                }
                // 追加文本
                contentDiv.append(event.data);
                scrollToBottom();
            };

            eventSource.onerror = function() {
                eventSource.close();
                contentDiv.append("<br><small>(连接断开)</small>");
            };
        }

        function appendMessage(username, text, avatar, isSelf, allowHtml = false) {
            const contentHtml = allowHtml ? text : $('<div>').text(text).html();
            const html = `
                <div class="message ${isSelf ? 'self' : ''}">
                    <div class="avatar">${avatar}</div>
                    <div class="content-wrapper">
                        ${!isSelf ? `<div class="username">${username}</div>` : ''}
                        <div class="content">${contentHtml}</div>
                    </div>
                </div>
            `;
            $('#messages').append(html);
            scrollToBottom();
        }

        function scrollToBottom() {
            $('#messages').scrollTop($('#messages')[0].scrollHeight);
        }
    }
});
