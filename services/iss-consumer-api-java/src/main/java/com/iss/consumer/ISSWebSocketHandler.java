package com.iss.consumer;

import org.eclipse.jetty.websocket.api.Session;
import org.eclipse.jetty.websocket.api.annotations.*;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@WebSocket
public class ISSWebSocketHandler {
    private static final Logger logger = LoggerFactory.getLogger(ISSWebSocketHandler.class);
    private final WebSocketBroadcaster broadcaster;
    private Session session;

    public ISSWebSocketHandler(WebSocketBroadcaster broadcaster) {
        this.broadcaster = broadcaster;
    }

    @OnWebSocketConnect
    public void onConnect(Session session) {
        this.session = session;
        broadcaster.addSession(session);
        logger.info("WebSocket client connected: {} (total: {})",
            session.getRemoteAddress(), broadcaster.getSessionCount());
    }

    @OnWebSocketClose
    public void onClose(int statusCode, String reason) {
        broadcaster.removeSession(session);
        logger.info("WebSocket client disconnected: {} (total: {})",
            session.getRemoteAddress(), broadcaster.getSessionCount());
    }

    @OnWebSocketError
    public void onError(Throwable error) {
        logger.error("WebSocket error", error);
    }

    @OnWebSocketMessage
    public void onMessage(String message) {
        logger.debug("Received message from client: {}", message);
    }
}
