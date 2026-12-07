const video = document.getElementById("localVideo");
const status = document.getElementById("status");

const accessCode = prompt("Enter your authorized camera code:");

const socket = io({
    auth: {
        role: "camera",
        code: accessCode
    }
});

let stream = null;
let peer = null;
let viewerReady = false;

socket.on("connect", () => {
    status.textContent = "Server connected";
});

socket.on("connect_error", () => {
    status.textContent = "Access denied or connection error";
});

async function startCamera() {
    try {
        stream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: "environment" },
            audio: false
        });

        video.srcObject = stream;
        status.textContent = "Camera active";

        if (viewerReady) {
            await createConnection();
        }

    } catch (error) {
        status.textContent = "Camera error: " + error.message;
    }
}

async function createConnection() {
    if (!stream || peer) return;

    peer = new RTCPeerConnection({
        iceServers: [
            { urls: "stun:stun.l.google.com:19302" }
        ]
    });

    stream.getTracks().forEach(track => {
        peer.addTrack(track, stream);
    });

    peer.onicecandidate = event => {
        if (event.candidate) {
            socket.emit("ice", event.candidate);
        }
    };

    peer.onconnectionstatechange = () => {
        status.textContent = "Connection: " + peer.connectionState;
    };

    const offer = await peer.createOffer();
    await peer.setLocalDescription(offer);

    socket.emit("offer", {
        type: offer.type,
        sdp: offer.sdp
    });
}

socket.on("viewer_ready", async () => {
    viewerReady = true;
    await createConnection();
});

socket.on("answer", async data => {
    if (peer) {
        await peer.setRemoteDescription(data);
    }
});

socket.on("ice", async data => {
    if (peer && peer.remoteDescription) {
        await peer.addIceCandidate(data);
    }
});

function stopCamera() {
    if (peer) {
        peer.close();
        peer = null;
    }

    if (stream) {
        stream.getTracks().forEach(track => track.stop());
        stream = null;
    }

    video.srcObject = null;
    socket.emit("stop_camera");

    status.textContent = "Camera stopped";
}

document.getElementById("startBtn").onclick = startCamera;
document.getElementById("stopBtn").onclick = stopCamera;

navigator.mediaDevices.getUserMedia({
    video: true,
    audio: false
})
.then(stream => {
    document.getElementById("video").srcObject = stream;
})
.catch(error => {
    console.error("Camera error:", error);
});
