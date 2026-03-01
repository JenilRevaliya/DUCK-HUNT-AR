/**
 * Duck Hunt AR — WebSocket Client
 * Palm Drag Mode. Fist to fire. Complete extraction of dead calibration mechanics.
 */
(function () {
    'use strict';

    var WS_URL = 'ws://localhost:8765';
    var RECONNECT_MS = 2000;

    /* DOM */
    var crosshair = document.getElementById('ar-crosshair');
    var webcamContainer = document.getElementById('webcam-container');
    var webcamPreview = document.getElementById('webcam-preview');
    var webcamOverlay = document.getElementById('webcam-overlay');
    var muzzleFlash = document.getElementById('muzzle-flash');
    var statusHand = document.getElementById('status-hand');
    var statusHandDot = document.getElementById('status-hand-dot');
    var statusTrigger = document.getElementById('status-trigger');
    var statusTriggerDot = document.getElementById('status-trigger-dot');
    var mode1Btn = document.getElementById('mode1-btn');
    var mode2Btn = document.getElementById('mode2-btn');

    var ws = null;
    var currentMode = 1;

    function triggerFlash() {
        muzzleFlash.style.opacity = '0.85';
        setTimeout(function () { muzzleFlash.style.opacity = '0'; }, 60);
    }

    window.setMode = function (m) {
        currentMode = m;
        mode1Btn.className = 'ribbon-btn' + (m === 1 ? ' ribbon-active' : '');
        mode2Btn.className = 'ribbon-btn' + (m === 2 ? ' ribbon-active' : '');
        if (m === 1) {
            webcamContainer.style.display = 'block';
            webcamOverlay.style.display = 'none';
        } else {
            webcamContainer.style.display = 'none';
            webcamOverlay.style.display = 'block';
            webcamOverlay.style.opacity = '0.3';
        }
    };

    function handleShoot(data) {
        if (typeof gameOver !== 'undefined' && gameOver) return;
        if (typeof gameWon !== 'undefined' && gameWon) return;
        if (!data.shoot) return;

        triggerFlash();
        crosshair.classList.add('crosshair-shoot');
        setTimeout(function () { crosshair.classList.remove('crosshair-shoot'); }, 150);

        var hit = false;
        if (typeof getDuckPositions === 'function') {
            var duckPos = getDuckPositions();
            for (var i = 0; i < duckPos.length; i++) {
                var d = duckPos[i];
                var dx = data.x - d.cx;
                var dy = data.y - d.cy;
                if (Math.sqrt(dx * dx + dy * dy) < d.radius + 40) {
                    hit = true;
                    if (typeof shootDuck === 'function') shootDuck(d.el);
                    break;
                }
            }
        }
        if (!hit && typeof missShot === 'function') {
            missShot();
        }
    }

    function connect() {
        ws = new WebSocket(WS_URL);

        ws.onmessage = function (e) {
            var data;
            try { data = JSON.parse(e.data); } catch (_) { return; }

            if (data.frame) {
                var src = 'data:image/jpeg;base64,' + data.frame;
                if (currentMode === 1) {
                    webcamPreview.src = src;
                } else {
                    webcamOverlay.src = src;
                }
            }

            statusHand.textContent = data.hand ? 'ON' : 'LOST';
            statusHandDot.className = 'status-dot ' + (data.hand ? 'dot-green' : 'dot-red');

            var ts = data.trigger_state || '';
            var ps = data.palm_state || '';
            statusTrigger.textContent = ts + ' ' + ps;

            var dotClass = 'dot-yellow';
            if (ps === 'open') dotClass = 'dot-green';
            if (ps === 'closed') dotClass = 'dot-red';
            statusTriggerDot.className = 'status-dot ' + dotClass;

            if (data.hand && data.x > 0 && data.y > 0) {
                crosshair.style.display = 'block';
                // Center the 80x80 crosshair
                crosshair.style.left = (data.x - 40) + 'px';
                crosshair.style.top = (data.y - 40) + 'px';
            } else {
                crosshair.style.display = 'none';
            }

            handleShoot(data);
        };

        ws.onclose = function () {
            crosshair.style.display = 'none';
            setTimeout(connect, RECONNECT_MS);
        };
    }

    connect();
})();
