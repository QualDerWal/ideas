const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

const player = { x: 320, y: 200, size: 20, speed: 4 };
let coin = newCoin();
let score = 0;
const keys = new Set();

function newCoin() {
  return { x: 20 + Math.random() * 600, y: 20 + Math.random() * 360, r: 8 };
}

addEventListener("keydown", (e) => keys.add(e.key.toLowerCase()));
addEventListener("keyup", (e) => keys.delete(e.key.toLowerCase()));

function update() {
  if (keys.has("arrowleft") || keys.has("a")) player.x -= player.speed;
  if (keys.has("arrowright") || keys.has("d")) player.x += player.speed;
  if (keys.has("arrowup") || keys.has("w")) player.y -= player.speed;
  if (keys.has("arrowdown") || keys.has("s")) player.y += player.speed;
  player.x = Math.max(0, Math.min(canvas.width - player.size, player.x));
  player.y = Math.max(0, Math.min(canvas.height - player.size, player.y));

  const dx = player.x + player.size / 2 - coin.x;
  const dy = player.y + player.size / 2 - coin.y;
  if (Math.hypot(dx, dy) < player.size / 2 + coin.r) {
    score++;
    coin = newCoin();
  }
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#4cc9f0";
  ctx.fillRect(player.x, player.y, player.size, player.size);
  ctx.fillStyle = "#ffd60a";
  ctx.beginPath();
  ctx.arc(coin.x, coin.y, coin.r, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#fff";
  ctx.font = "16px sans-serif";
  ctx.fillText("Punkte: " + score, 10, 22);
}

function loop() {
  update();
  draw();
  requestAnimationFrame(loop);
}
loop();
