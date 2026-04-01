package com.lta.mockcrm.model;

import java.time.Instant;

public class CrmResponse {
    private boolean success;
    private String message;
    private Object data;
    private Instant timestamp;

    public CrmResponse(boolean success, String message, Object data) {
        this.success = success;
        this.message = message;
        this.data = data;
        this.timestamp = Instant.now();
    }

    public static CrmResponse ok(String message, Object data) {
        return new CrmResponse(true, message, data);
    }

    public static CrmResponse error(String message) {
        return new CrmResponse(false, message, null);
    }

    // Getters
    public boolean isSuccess() { return success; }
    public String getMessage() { return message; }
    public Object getData() { return data; }
    public Instant getTimestamp() { return timestamp; }
}
