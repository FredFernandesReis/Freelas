(function () {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${protocol}://${location.host}/ws/notifications/`);
  socket.onmessage = function (e) {
    try {
      const data = JSON.parse(e.data);
      if (data.type === "notification") {
        // Atualiza badge se existir
        const badge = document.querySelector(".bi-bell")?.parentElement?.querySelector(".badge");
        if (badge) {
          badge.textContent = String(parseInt(badge.textContent || "0", 10) + 1);
        } else {
          const bell = document.querySelector(".bi-bell")?.parentElement;
          if (bell) {
            const span = document.createElement("span");
            span.className = "badge text-bg-danger";
            span.textContent = "1";
            bell.appendChild(span);
          }
        }
        if (Notification && Notification.permission === "granted") {
          new Notification(data.title, { body: data.message });
        }
      }
    } catch (_) {}
  };
  if (window.Notification && Notification.permission === "default") {
    Notification.requestPermission();
  }
})();
