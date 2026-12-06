const video = document.getElementById("remoteVideo");
const status = document.getElementById("status");

const accessCode = prompt("Enter your authorized viewer code:");

const socket = io({
    auth: {
        role: "viewer",
        code: accessCode
    }
});

let peer = null;
let pendingICE = [];

socket.on("connect", () => {
    status.textContent = "Connected. Waiting for camera...";
});

socket.on("connect_error", () => {
    status.textContent = "Access denied or connection error";
});

socket.on("offer", async offer => {
    if (peer) peer.close();

    peer = new RTCPeerConnection({
        iceServers: [
            { urls: "stun:stun.l.google.com:19302" }
        ]
    });

    pendingICE = [];

    peer.ontrack = event => {
        video.srcObject = event.streams[0];
        status.textContent = "Live camera streaming";
    };

    peer.onicecandidate = event => {
        if (event.candidate) {
            socket.emit("ice", event.candidate);
        }
    };

    peer.onconnectionstatechange = () => {
        status.textContent = "Connection: " + peer.connectionState;
    };

    await peer.setRemoteDescription(offer);

    for (const candidate of pendingICE) {
        await peer.addIceCandidate(candidate);
    }

    pendingICE = [];

    const answer = await peer.createAnswer();
    await peer.setLocalDescription(answer);

    socket.emit("answer", {
        type: answer.type,
        sdp: answer.sdp
    });
});

socket.on("ice", async candidate => {
    if (!peer) {
        pendingICE.push(candidate);
        return;
    }

    if (peer.remoteDescription) {
        await peer.addIceCandidate(candidate);
    } else {
        pendingICE.push(candidate);
    }
});

socket.on("camera_stopped", () => {
    if (peer) {
        peer.close();
        peer = null;
    }

    video.srcObject = null;
    pendingICE = [];

    status.textContent = "Camera owner stopped streaming";
});