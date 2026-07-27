(function () {
  const app = document.getElementById("chat-app");
  if (!app) return;

  const convId = app.dataset.conversation;
  const userId = parseInt(app.dataset.user, 10);
  const uploadUrl = app.dataset.upload;
  const msgs = document.getElementById("msgs");
  const typingEl = document.getElementById("typing");
  const form = document.getElementById("compose");
  const input = document.getElementById("input");
  const fileInput = document.getElementById("file");
  const btnFile = document.getElementById("btn-file");

  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${protocol}://${location.host}/ws/chat/${convId}/`);

  let typingTimer;

  function appendBubble(html, mine) {
    const div = document.createElement("div");
    div.className = "bubble " + (mine ? "me" : "them");
    div.innerHTML = html;
    msgs.appendChild(div);
    msgs.scrollTop = msgs.scrollHeight;
  }

  socket.onopen = function () {
    socket.send(JSON.stringify({ type: "read" }));
  };

  socket.onmessage = function (e) {
    const data = JSON.parse(e.data);
    if (data.type === "message") {
      const mine = data.sender_id === userId;
      appendBubble(
        `${escapeHtml(data.content)}<div class="small opacity-75">${data.created_at}</div>`,
        mine
      );
      if (!mine) socket.send(JSON.stringify({ type: "read" }));
    } else if (data.type === "typing") {
      typingEl.textContent = `${data.user_name} está digitando...`;
      clearTimeout(typingTimer);
      typingTimer = setTimeout(() => (typingEl.textContent = ""), 1500);
    } else if (data.type === "read") {
      // opcional: marcar visualizado
    }
  };

  input.addEventListener("input", function () {
    socket.send(JSON.stringify({ type: "typing" }));
  });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    const content = input.value.trim();
    if (!content || socket.readyState !== WebSocket.OPEN) return;
    socket.send(JSON.stringify({ type: "message", content }));
    input.value = "";
  });

  btnFile.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", async function () {
    if (!fileInput.files.length) return;
    const fd = new FormData();
    fd.append("file", fileInput.files[0]);
    const csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
    const res = await fetch(uploadUrl, {
      method: "POST",
      headers: { "X-CSRFToken": csrf },
      body: fd,
    });
    const data = await res.json();
    if (data.url) {
      const mine = true;
      if (data.msg_type === "image") {
        appendBubble(`<img src="${data.url}" style="max-width:220px;border-radius:8px;"><div class="small opacity-75">${data.created_at}</div>`, mine);
      } else {
        appendBubble(`<a href="${data.url}" target="_blank" style="color:#fff">📄 ${escapeHtml(data.content)}</a><div class="small opacity-75">${data.created_at}</div>`, mine);
      }
    } else if (data.error) {
      alert(data.error);
    }
    fileInput.value = "";
  });

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  msgs.scrollTop = msgs.scrollHeight;
})();
