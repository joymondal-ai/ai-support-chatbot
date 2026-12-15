/*!
 * AI Support Chatbot - embeddable chat bubble. One line on any website:
 *   <script src="https://YOUR-SERVER/static/chat-widget.js"
 *           data-endpoint="https://YOUR-SERVER/api/chat"
 *           data-title="Support" data-color="#0f766e"
 *           data-greeting="Hi! How can I help?"></script>
 */
(function () {
  var s = document.currentScript || {};
  var ds = s.dataset || {};
  var endpoint = ds.endpoint || "/api/chat";
  var title = ds.title || "Support";
  var color = ds.color || "#0f766e";
  var greeting = ds.greeting || "Hi! How can I help you today?";
  var history = [];

  var css =
    ".acb-btn{position:fixed;right:20px;bottom:20px;width:58px;height:58px;border-radius:50%;border:0;cursor:pointer;color:#fff;font-size:26px;box-shadow:0 8px 24px rgba(0,0,0,.2);z-index:2147483000;background:" + color + "}" +
    ".acb-box{position:fixed;right:20px;bottom:90px;width:360px;max-width:calc(100vw - 40px);height:520px;max-height:calc(100vh - 120px);background:#fff;border-radius:16px;box-shadow:0 12px 40px rgba(0,0,0,.2);display:none;flex-direction:column;overflow:hidden;z-index:2147483000;font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#0f172a}" +
    ".acb-box.open{display:flex}.acb-head{padding:14px 16px;color:#fff;font-weight:600;display:flex;justify-content:space-between;align-items:center;background:" + color + "}" +
    ".acb-head button{background:none;border:0;color:#fff;font-size:20px;cursor:pointer}" +
    ".acb-log{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:10px;background:#f8fafc}" +
    ".acb-m{max-width:85%;padding:9px 12px;border-radius:14px;white-space:pre-wrap;word-wrap:break-word}" +
    ".acb-bot{background:#fff;border:1px solid #e2e8f0;align-self:flex-start;border-bottom-left-radius:4px}" +
    ".acb-me{color:#fff;align-self:flex-end;border-bottom-right-radius:4px;background:" + color + "}" +
    ".acb-src{font-size:11px;color:#64748b;margin-top:4px}" +
    ".acb-form{display:flex;border-top:1px solid #e2e8f0}.acb-form input{flex:1;border:0;padding:14px;font:inherit;outline:none}" +
    ".acb-form button{border:0;background:none;color:" + color + ";font-weight:700;padding:0 16px;cursor:pointer}" +
    ".acb-typing{color:#64748b;font-style:italic}";
  var style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  var btn = document.createElement("button");
  btn.className = "acb-btn";
  btn.setAttribute("aria-label", "Open chat");
  btn.textContent = "💬";
  var box = document.createElement("div");
  box.className = "acb-box";
  box.setAttribute("role", "dialog");
  box.innerHTML =
    '<div class="acb-head"><span></span><button aria-label="Close chat">×</button></div>' +
    '<div class="acb-log" aria-live="polite"></div>' +
    '<form class="acb-form"><input placeholder="Type your question..." maxlength="2000" aria-label="Message"><button type="submit">Send</button></form>';
  box.querySelector(".acb-head span").textContent = title;
  document.body.appendChild(btn);
  document.body.appendChild(box);

  var log = box.querySelector(".acb-log");
  var form = box.querySelector("form");
  var input = form.querySelector("input");

  function add(text, who, sources) {
    var m = document.createElement("div");
    m.className = "acb-m " + (who === "me" ? "acb-me" : "acb-bot");
    m.textContent = text; // textContent: never render bot/user text as HTML
    if (sources && sources.length) {
      var src = document.createElement("div");
      src.className = "acb-src";
      src.textContent = "Source: " + sources.join(", ");
      m.appendChild(src);
    }
    log.appendChild(m);
    log.scrollTop = log.scrollHeight;
    return m;
  }

  var greeted = false;
  function toggle() {
    box.classList.toggle("open");
    if (box.classList.contains("open")) {
      if (!greeted) { add(greeting, "bot"); greeted = true; }
      input.focus();
    }
  }
  btn.addEventListener("click", toggle);
  box.querySelector(".acb-head button").addEventListener("click", toggle);

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var text = input.value.trim();
    if (!text) return;
    input.value = "";
    add(text, "me");
    var typing = add("Typing...", "bot");
    typing.classList.add("acb-typing");
    fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history: history.slice(-6) }),
    })
      .then(function (r) {
        return r.json().then(function (j) {
          if (!r.ok) throw new Error(j.detail || "Something went wrong.");
          return j;
        });
      })
      .then(function (j) {
        typing.remove();
        add(j.answer, "bot", j.sources);
        history.push({ role: "user", content: text }, { role: "assistant", content: j.answer });
      })
      .catch(function (err) {
        typing.remove();
        add(typeof err.message === "string" ? err.message : "Sorry, something went wrong.", "bot");
      });
  });
})();
