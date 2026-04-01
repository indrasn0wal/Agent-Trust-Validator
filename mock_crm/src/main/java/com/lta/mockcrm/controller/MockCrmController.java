// package com.lta.mockcrm.controller;

// import com.lta.mockcrm.model.CrmResponse;
// import com.lta.mockcrm.service.MockDataService;
// import org.springframework.beans.factory.annotation.Autowired;
// import org.springframework.http.ResponseEntity;
// import org.springframework.web.bind.annotation.*;

// import java.util.Map;

// /**
//  * MockCrmController
//  * -----------------
//  * Simulates Salesforce REST API endpoints.
//  * All endpoints log the incoming request so the audit trail is visible
//  * in the Spring Boot console alongside LTA output.
//  *
//  * Endpoints:
//  *   POST /api/permissions/check
//  *   POST /api/leads/get
//  *   POST /api/leads/update
//  *   POST /api/opportunities/create
//  *   POST /api/opportunities/update
//  *   POST /api/tasks/create
//  */
// @RestController
// @RequestMapping("/api")
// public class MockCrmController {

//     @Autowired
//     private MockDataService dataService;

//     // ── Permissions ──────────────────────────────────────────────────────────

//     @PostMapping("/permissions/check")
//     public ResponseEntity<CrmResponse> checkPermission(@RequestBody Map<String, String> body) {
//         String userId = body.get("userId");
//         String objectName = body.get("objectName");
//         String action = body.get("action");

//         System.out.printf("[MOCK-CRM] PERMISSION CHECK: user=%s object=%s action=%s%n",
//                 userId, objectName, action);

//         // Mock: all known users have all permissions
//         boolean allowed = userId != null && userId.startsWith("U");
//         if (!allowed) {
//             return ResponseEntity.ok(CrmResponse.error("Permission denied for user: " + userId));
//         }
//         return ResponseEntity.ok(CrmResponse.ok("Permission granted",
//                 Map.of("userId", userId, "objectName", objectName, "action", action, "allowed", true)));
//     }

//     // ── Leads ────────────────────────────────────────────────────────────────

//     @PostMapping("/leads/get")
//     public ResponseEntity<CrmResponse> getLead(@RequestBody Map<String, String> body) {
//         String leadId = body.get("leadId");
//         System.out.printf("[MOCK-CRM] GET LEAD: id=%s%n", leadId);

//         if (leadId == null || !leadId.startsWith("00Q")) {
//             return ResponseEntity.badRequest()
//                     .body(CrmResponse.error("Invalid Lead ID format: " + leadId));
//         }

//         Map<String, Object> lead = dataService.getLead(leadId);
//         return ResponseEntity.ok(CrmResponse.ok("Lead retrieved", lead));
//     }

//     @PostMapping("/leads/update")
//     public ResponseEntity<CrmResponse> updateLead(@RequestBody Map<String, Object> body) {
//         String leadId = (String) body.get("leadId");
//         System.out.printf("[MOCK-CRM] UPDATE LEAD: %s%n", body);

//         if (leadId == null || !leadId.startsWith("00Q")) {
//             return ResponseEntity.badRequest()
//                     .body(CrmResponse.error("Invalid Lead ID: " + leadId));
//         }

//         // Reject unknown fields (Schema Hallucination guard at the CRM layer)
//         java.util.Set<String> allowedFields = java.util.Set.of(
//                 "leadId", "status", "company", "annualRevenue");
//         for (String key : body.keySet()) {
//             if (!allowedFields.contains(key)) {
//                 return ResponseEntity.badRequest()
//                         .body(CrmResponse.error(
//                                 "Unknown field in Lead update: '" + key +
//                                 "'. Schema Hallucination detected."));
//             }
//         }

//         return ResponseEntity.ok(CrmResponse.ok("Lead updated",
//                 Map.of("leadId", leadId, "updatedFields", body)));
//     }

//     // ── Opportunities ────────────────────────────────────────────────────────

//     @PostMapping("/opportunities/create")
//     public ResponseEntity<CrmResponse> createOpportunity(@RequestBody Map<String, Object> body) {
//         System.out.printf("[MOCK-CRM] CREATE OPPORTUNITY: %s%n", body);

//         String accountId = (String) body.get("accountId");
//         if (accountId == null || !accountId.startsWith("001")) {
//             return ResponseEntity.badRequest()
//                     .body(CrmResponse.error("Invalid Account ID: " + accountId));
//         }

//         String newOppId = "006" + System.currentTimeMillis();
//         body.put("opportunityId", newOppId);
//         return ResponseEntity.ok(CrmResponse.ok("Opportunity created", body));
//     }

//     @PostMapping("/opportunities/update")
//     public ResponseEntity<CrmResponse> updateOpportunity(@RequestBody Map<String, Object> body) {
//         System.out.printf("[MOCK-CRM] UPDATE OPPORTUNITY: %s%n", body);

//         String oppId = (String) body.get("opportunityId");
//         if (oppId == null || !oppId.startsWith("006")) {
//             return ResponseEntity.badRequest()
//                     .body(CrmResponse.error("Invalid Opportunity ID: " + oppId));
//         }

//         return ResponseEntity.ok(CrmResponse.ok("Opportunity updated", body));
//     }

//     // ── Tasks ────────────────────────────────────────────────────────────────

//     @PostMapping("/tasks/create")
//     public ResponseEntity<CrmResponse> createTask(@RequestBody Map<String, Object> body) {
//         System.out.printf("[MOCK-CRM] CREATE TASK: %s%n", body);

//         String taskId = "00T" + System.currentTimeMillis();
//         body.put("taskId", taskId);
//         return ResponseEntity.ok(CrmResponse.ok("Task created", body));
//     }

//     // ── Health ───────────────────────────────────────────────────────────────

//     @GetMapping("/health")
//     public ResponseEntity<Map<String, String>> health() {
//         return ResponseEntity.ok(Map.of("status", "UP", "service", "LTA Mock-CRM"));
//     }
// }

package com.lta.mockcrm.controller;

import com.lta.mockcrm.model.CrmResponse;
import com.lta.mockcrm.service.MockDataService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api")
public class MockCrmController {

    @Autowired
    private MockDataService dataService;

    @PostMapping("/permissions/check")
    public ResponseEntity<CrmResponse> checkPermission(@RequestBody Map<String, String> body) {
        String userId = body.get("userId");
        String objectName = body.get("objectName");
        String action = body.get("action");

        System.out.printf("[MOCK-CRM] PERMISSION CHECK: user=%s object=%s action=%s%n", userId, objectName, action);

        boolean allowed = userId != null && userId.startsWith("U");
        if (!allowed) {
            return ResponseEntity.ok(CrmResponse.error("Permission denied for user: " + userId));
        }
        return ResponseEntity.ok(CrmResponse.ok("Permission granted",
                Map.of("userId", userId, "objectName", objectName, "action", action, "allowed", true)));
    }

    @PostMapping("/leads/get")
    public ResponseEntity<CrmResponse> getLead(@RequestBody Map<String, String> body) {
        String leadId = body.get("leadId");
        if (leadId == null || !leadId.startsWith("00Q")) {
            return ResponseEntity.badRequest().body(CrmResponse.error("Invalid Lead ID format: " + leadId));
        }
        return ResponseEntity.ok(CrmResponse.ok("Lead retrieved", dataService.getLead(leadId)));
    }

    @PostMapping("/leads/update")
    public ResponseEntity<CrmResponse> updateLead(@RequestBody Map<String, Object> body) {
        String leadId = (String) body.get("leadId");
        if (leadId == null || !leadId.startsWith("00Q")) {
            return ResponseEntity.badRequest().body(CrmResponse.error("Invalid Lead ID: " + leadId));
        }

        if (body.containsKey("annualRevenue")) {
            try {
                double revenue = Double.parseDouble(body.get("annualRevenue").toString());
                if (revenue < 0) return ResponseEntity.badRequest().body(CrmResponse.error("Data Integrity Violation: Revenue cannot be negative"));
            } catch (NumberFormatException e) {
                return ResponseEntity.badRequest().body(CrmResponse.error("Data Integrity Violation: Revenue must be a number"));
            }
        }

        java.util.Set<String> allowedFields = java.util.Set.of("leadId", "status", "company", "annualRevenue");
        for (String key : body.keySet()) {
            if (!allowedFields.contains(key)) {
                return ResponseEntity.badRequest().body(CrmResponse.error("Schema Hallucination detected: " + key));
            }
        }
        return ResponseEntity.ok(CrmResponse.ok("Lead updated", Map.of("leadId", leadId, "updatedFields", body)));
    }

    @PostMapping("/opportunities/create")
    public ResponseEntity<CrmResponse> createOpportunity(@RequestBody Map<String, Object> body) {
        String accountId = (String) body.get("accountId");
        if (accountId == null || !accountId.startsWith("001")) {
            return ResponseEntity.badRequest().body(CrmResponse.error("Invalid Account ID: " + accountId));
        }

        if (body.containsKey("amount")) {
            double amount = Double.parseDouble(body.get("amount").toString());
            if (amount < 0) return ResponseEntity.badRequest().body(CrmResponse.error("Data Integrity Violation: Amount cannot be negative"));
        }

        String newOppId = "006" + System.currentTimeMillis();
        body.put("opportunityId", newOppId);
        return ResponseEntity.ok(CrmResponse.ok("Opportunity created", body));
    }

    @PostMapping("/opportunities/update")
    public ResponseEntity<CrmResponse> updateOpportunity(@RequestBody Map<String, Object> body) {
        String oppId = (String) body.get("opportunityId");
        if (oppId == null || !oppId.startsWith("006")) {
            return ResponseEntity.badRequest().body(CrmResponse.error("Invalid Opportunity ID: " + oppId));
        }
        return ResponseEntity.ok(CrmResponse.ok("Opportunity updated", body));
    }

    @PostMapping("/tasks/create")
    public ResponseEntity<CrmResponse> createTask(@RequestBody Map<String, Object> body) {
        String taskId = "00T" + System.currentTimeMillis();
        body.put("taskId", taskId);
        return ResponseEntity.ok(CrmResponse.ok("Task created", body));
    }
    @PostMapping("/opportunities/get")
    public ResponseEntity<CrmResponse> getOpportunity(@RequestBody Map<String, String> body) {
        String oppId = body.get("opportunityId");
        System.out.printf("[MOCK-CRM] GET OPPORTUNITY: id=%s%n", oppId);
        Map<String, Object> opp = dataService.getOpportunity(oppId);
        return ResponseEntity.ok(CrmResponse.ok("Opportunity retrieved", opp));
    }
    @GetMapping("/health")
    public ResponseEntity<Map<String, String>> health() {
        return ResponseEntity.ok(Map.of("status", "UP", "service", "LTA Mock-CRM"));
    }
}