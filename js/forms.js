// Sends a listener form to Web3Forms without leaving the page. Without
// JavaScript the form still posts normally and Web3Forms shows its own page.
document.querySelectorAll("form.pod-form").forEach(function (form) {
  var status = form.querySelector(".form-status");
  var button = form.querySelector("button[type=submit]");
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    button.disabled = true;
    status.className = "form-status";
    status.textContent = "Sending…";
    fetch(form.action, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } })
      .then(function (response) { return response.json(); })
      .then(function (data) {
        if (!data.success) throw new Error(data.message || "not sent");
        var done = document.createElement("div");
        done.className = "form-done";
        done.setAttribute("role", "status");
        done.tabIndex = -1;
        done.innerHTML = "<h2>Thank you</h2><p></p>";
        done.querySelector("p").textContent = form.dataset.thanks;
        form.replaceWith(done);
        done.focus();
      })
      .catch(function () {
        button.disabled = false;
        status.className = "form-status form-error";
        status.textContent = "That didn't send. Please check your connection and try again.";
      });
  });
});
