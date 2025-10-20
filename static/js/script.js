

document.addEventListener('DOMContentLoaded', () => {
    const chatBox = document.getElementById('chat-box');
    const input = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');

    // Load chat history
    fetch('/load')
        .then(res => res.json())
        .then(messages => {
            messages.forEach(msg => {
                appendMessage('user', msg.user);
                appendMessage('bot', msg.bot);
            });
        });

    // Send message
    sendBtn.addEventListener('click', sendMessage);
    input.addEventListener('keypress', e => {
        if (e.key === 'Enter') sendMessage();
    });

    function sendMessage() {
        const message = input.value.trim();
        if (!message) return;

        appendMessage('user', message);
        input.value = '';

        fetch('/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        })
            .then(res => res.json())
            .then(data => {
                appendMessage('bot', data.reply);
            })
            .catch(() => appendMessage('bot', "Error contacting Gemini API."));
    }

    function appendMessage(sender, text) {
        const msg = document.createElement('div');
        msg.classList.add('message', sender);
        msg.textContent = text;
        chatBox.appendChild(msg);
        chatBox.scrollTop = chatBox.scrollHeight;
    }
});
