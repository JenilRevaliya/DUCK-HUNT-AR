/* Duck Hunt AR — Game Logic */
var ducks = [];
var duckImageNames = ["duck-left.gif", "duck-right.gif"];
var duckWidth = 172;
var duckHeight = 167;
var duckVelocityX = 1.5;
var duckVelocityY = 1.5;

var gameWidth = window.innerWidth;
var gameHeight = window.innerHeight * 3 / 4;

var score = 0;
var bullets = 5;
var gameStarted = false;
var gameOver = false;
var gameWon = false;
var timerSeconds = 180;
var timerInterval = null;

function startGame() {
    if (gameStarted) return;
    gameStarted = true;
    gameOver = false;
    gameWon = false;
    score = 0;
    bullets = 5;
    timerSeconds = 180;
    updateHUD();
    document.getElementById('game-hud').style.display = 'flex';
    setTimeout(addDucks, 2000);
    setInterval(moveDucks, 1000 / 60);
    timerInterval = setInterval(tickTimer, 1000);
}

function updateHUD() {
    document.getElementById('hud-score').textContent = 'SCORE: ' + score;
    var bulletStr = '';
    for (var i = 0; i < 5; i++) {
        bulletStr += i < bullets ? '●' : '○';
    }
    document.getElementById('hud-bullets').textContent = bulletStr;
    var m = Math.floor(timerSeconds / 60);
    var s = timerSeconds % 60;
    document.getElementById('hud-timer').textContent = m + ':' + (s < 10 ? '0' : '') + s;
}

function tickTimer() {
    if (gameOver || gameWon || !gameStarted) return;
    timerSeconds--;
    updateHUD();
    if (timerSeconds <= 0) {
        endGame(false);
    }
}

function endGame(won) {
    if (won) {
        gameWon = true;
        document.getElementById('end-overlay').style.display = 'flex';
        document.getElementById('end-title').textContent = 'YOU WIN!';
        document.getElementById('end-title').style.color = '#06d6a0';
        document.getElementById('end-subtitle').textContent = 'Score: ' + score;
    } else {
        gameOver = true;
        document.getElementById('end-overlay').style.display = 'flex';
        document.getElementById('end-title').textContent = 'GAME OVER';
        document.getElementById('end-title').style.color = '#e63946';
        document.getElementById('end-subtitle').textContent = 'Score: ' + score;
    }
    clearInterval(timerInterval);
    /* Remove all ducks */
    for (var i = 0; i < ducks.length; i++) {
        try { document.body.removeChild(ducks[i].image); } catch (e) { }
    }
    ducks = [];
}

function addDucks() {
    if (!gameStarted || gameOver || gameWon) return;
    ducks = [];
    var duckImageName = duckImageNames[Math.floor(Math.random() * 2)];
    var duckImage = document.createElement("img");
    duckImage.src = duckImageName;
    duckImage.width = duckWidth;
    duckImage.height = duckHeight;
    duckImage.draggable = false;
    duckImage.style.position = "absolute";
    duckImage.className = "duck-target";
    duckImage.setAttribute('data-duck', 'true');
    document.body.appendChild(duckImage);

    var duck = {
        image: duckImage,
        x: randomPosition(gameWidth - duckWidth),
        y: randomPosition(gameHeight - duckHeight - 100) + 80,
        velocityX: duckVelocityX * (Math.random() > 0.5 ? 1 : -1),
        velocityY: duckVelocityY * (Math.random() > 0.5 ? 1 : -1)
    };
    duck.image.style.left = duck.x + "px";
    duck.image.style.top = duck.y + "px";
    if (duck.velocityX < 0) duck.image.src = duckImageNames[0];
    ducks.push(duck);
}

function shootDuck(el) {
    if (gameOver || gameWon) return;
    try { new Audio("duck-shot.mp3").play(); } catch (e) { }
    score++;

    try { document.body.removeChild(el); } catch (e) { }

    var remaining = [];
    for (var j = 0; j < ducks.length; j++) {
        if (ducks[j].image !== el) remaining.push(ducks[j]);
    }
    ducks = remaining;
    updateHUD();

    if (score >= 10) {
        endGame(true);
        return;
    }

    if (ducks.length === 0) addDog();
}

function missShot() {
    if (gameOver || gameWon) return;
    bullets--;
    updateHUD();
    if (bullets <= 0) {
        endGame(false);
    }
}

function moveDucks() {
    for (var i = 0; i < ducks.length; i++) {
        var d = ducks[i];
        d.x += d.velocityX;
        if (d.x < 0 || d.x + duckWidth > gameWidth) {
            d.x -= d.velocityX;
            d.velocityX *= -1;
            d.image.src = d.velocityX < 0 ? duckImageNames[0] : duckImageNames[1];
        }
        d.y += d.velocityY;
        if (d.y < 80 || d.y + duckHeight > gameHeight) {
            d.y -= d.velocityY;
            d.velocityY *= -1;
        }
        d.image.style.left = d.x + "px";
        d.image.style.top = d.y + "px";
    }
}

function addDog() {
    if (gameOver || gameWon) return;
    var dogImage = document.createElement("img");
    dogImage.src = "dog-duck1.png";
    dogImage.width = 172;
    dogImage.height = 152;
    dogImage.draggable = false;
    dogImage.style.position = "fixed";
    dogImage.style.bottom = "0px";
    dogImage.style.left = "50%";
    dogImage.style.transform = "translateX(-50%)";
    dogImage.style.zIndex = "50";
    dogImage.className = "dog-sprite";
    document.body.appendChild(dogImage);
    try { new Audio("dog-score.mp3").play(); } catch (e) { }
    setTimeout(function () {
        try { document.body.removeChild(dogImage); } catch (e) { }
        setTimeout(addDucks, 4000);
    }, 5000);
}

function randomPosition(limit) {
    return Math.floor(Math.random() * Math.max(limit, 50));
}

function getDuckPositions() {
    var positions = [];
    for (var i = 0; i < ducks.length; i++) {
        var d = ducks[i];
        positions.push({
            el: d.image,
            cx: d.x + duckWidth / 2,
            cy: d.y + duckHeight / 2,
            radius: Math.max(duckWidth, duckHeight) / 2
        });
    }
    return positions;
}