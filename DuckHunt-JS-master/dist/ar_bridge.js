(function () {
    console.log("🚀 AR Bridge Initializing...");

    const WS_URL = "ws://localhost:8765";
    const xh = document.getElementById('ar-crosshair');
    const webcam = document.getElementById('ar-webcam-preview');
    const webcamDot = document.getElementById('ar-webcam-dot');
    const arStatus = document.getElementById('ar-status-panel');
    const xhPath = xh.querySelector('path');
    const activationBox = document.getElementById('ar-activation-box');
    let ws = null;

    function getGame() {
        return window.duckHuntGame || null;
    }

    function setCrosshairColor(color) {
        if (xhPath) xhPath.setAttribute('stroke', color);
    }

    function triggerFlash() {
        webcamDot.classList.add('ar-shoot-flash');
        xh.classList.add('xh-animate-shoot');
        setCrosshairColor('#ffffff');

        setTimeout(() => {
            webcamDot.classList.remove('ar-shoot-flash');
            xh.classList.remove('xh-animate-shoot');
            setCrosshairColor('#e63946');
        }, 150);
    }

    function connect() {
        ws = new WebSocket(WS_URL);

        ws.onopen = () => {
            console.log("✅ AR Connected");
            arStatus.innerHTML = "SYSTEM: READY";
        };

        ws.onmessage = (e) => {
            let data;
            try { data = JSON.parse(e.data); } catch (_) { return; }

            if (data.frame) {
                webcam.src = 'data:image/jpeg;base64,' + data.frame;
            }

            if (data.hand) {
                webcam.style.display = 'block';
                xh.style.display = data.activated ? 'block' : 'none';

                if (!data.activated) {
                    activationBox.style.display = 'block';
                    if (data.in_box) {
                        activationBox.classList.add('box-green');
                        arStatus.innerHTML = "HOLD STILL...";
                    } else {
                        activationBox.classList.remove('box-green');
                        arStatus.innerHTML = "CENTER PALM IN BOX";
                    }
                } else {
                    activationBox.style.display = 'none';
                    arStatus.innerHTML = "SYSTEM: ACTIVE";
                }

                xh.style.left = data.x + "px";
                xh.style.top = data.y + "px";

                const rw = 240 / 640;
                const rh = 180 / 480;
                webcamDot.style.left = (data.lx * rw) + "px";
                webcamDot.style.top = (data.ly * rh) + "px";
            } else {
                xh.style.display = 'none';
                webcam.style.display = 'none';
                activationBox.style.display = 'none';
                arStatus.innerHTML = "SEARCHING...";
            }

            if (data.shoot_bool === true) {
                triggerFlash();
                let game = getGame();
                if (game && typeof game.handleClick === 'function') {
                    const fakeEvent = {
                        data: {
                            global: { x: data.x, y: data.y }
                        }
                    };
                    game.handleClick(fakeEvent);
                }
            }
        };

        ws.onclose = () => {
            console.log("❌ AR Disconnected. Retrying...");
            arStatus.innerHTML = "OFFLINE";
            setTimeout(connect, 2000);
        };
    }

    connect();
})();
