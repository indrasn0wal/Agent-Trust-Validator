package com.lta.mockcrm.service;

import org.springframework.stereotype.Service;
import java.util.HashMap;
import java.util.Map;

/**
 * MockDataService
 * ---------------
 * In-memory store of fake Salesforce records.
 * Pre-seeded with test data matching the Python test scenarios.
 */
@Service
public class MockDataService {

    private final Map<String, Map<String, Object>> leads = new HashMap<>();
    private final Map<String, Map<String, Object>> opportunities = new HashMap<>();

    public MockDataService() {
        // Seed leads
        leads.put("00Q000000001AAA", Map.of(
                "id", "00Q000000001AAA",
                "firstName", "John",
                "lastName", "Doe",
                "company", "Acme Corp",
                "status", "Open - Not Contacted",
                "annualRevenue", 5000000.0
        ));

        // Seed opportunities
        opportunities.put("006000000001CCC", Map.of(
                "id", "006000000001CCC",
                "name", "Acme Corp Enterprise Deal",
                "stage", "Negotiation/Review",
                "amount", 120000.0,
                "accountId", "001000000001BBB"
        ));
        opportunities.put("006000000001DDD", Map.of(
                "id", "006000000001DDD",
                "name", "Beta Corp Mid-Market",
                "stage", "Proposal/Price Quote",
                "amount", 45000.0,
                "accountId", "001000000002CCC"
        ));
    }

    public Map<String, Object> getLead(String leadId) {
        return leads.getOrDefault(leadId, Map.of(
                "id", leadId,
                "status", "Open - Not Contacted",
                "company", "Unknown"
        ));
    }

    public Map<String, Object> getOpportunity(String oppId) {
        return opportunities.getOrDefault(oppId, Map.of(
                "id", oppId,
                "stage", "Prospecting",
                "amount", 0.0
        ));
    }
}
