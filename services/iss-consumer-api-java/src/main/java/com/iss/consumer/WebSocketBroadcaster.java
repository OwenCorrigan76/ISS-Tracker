package com.iss.consumer;

import org.eclipse.jetty.websocket.api.Session;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

public class WebSocketBroadcaster {
    private static final Logger logger = LoggerFactory.getLogger(WebSocketBroadcaster.class);
    private final Set<Session> sessions = ConcurrentHashMap.newKeySet();

    public void addSession(Session session) {
        sessions.add(session);
    }

    public void removeSession(Session session) {
        sessions.remove(session);
    }

    public int getSessionCount() {
        return sessions.size();
    }

    public void broadcast(String message) {
        logger.info("Broadcasting message to {} sessions", sessions.size());
        sessions.removeIf(session -> {
            try {
                if (session.isOpen()) {
                    logger.info("Sending message to WebSocket client");
                    session.getRemote().sendString(message);
                    logger.info("Message sent successfully");
                    return false;
                }
                logger.warn("Session is closed, removing");
                return true;
            } catch (IOException e) {
                logger.error("Failed to send message to client", e);
                return true;
            }
        });
    }
}
