// The latest-episode player at the bottom of the home page. It tries to start
// playing as the page loads. Browsers only allow that for sites a visitor has
// played audio on before; when it is refused the player just waits for a tap.
// A visitor who pauses or closes it is not auto-played again in that tab.
(function () {
  var bar = document.getElementById("now");
  var audio = document.getElementById("now-audio");
  if (!bar || !audio) return;
  var KEY = "bc-no-autoplay";
  var started = false;
  document.body.classList.add("has-now");

  audio.addEventListener("playing", function () { started = true; });
  audio.addEventListener("pause", function () {
    if (started && !audio.ended) sessionStorage.setItem(KEY, "1");
  });
  bar.querySelector(".now-close").addEventListener("click", function () {
    audio.pause();
    sessionStorage.setItem(KEY, "1");
    bar.remove();
    document.body.classList.remove("has-now");
  });
  // Only one episode plays at a time.
  document.addEventListener("play", function (event) {
    document.querySelectorAll("audio").forEach(function (other) {
      if (other !== event.target) other.pause();
    });
  }, true);

  if (!sessionStorage.getItem(KEY)) {
    var attempt = audio.play();
    if (attempt && attempt.catch) attempt.catch(function () { /* blocked: wait for a tap */ });
  }
})();
