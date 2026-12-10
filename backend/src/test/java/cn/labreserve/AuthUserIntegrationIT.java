package cn.labreserve;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.transaction.annotation.Transactional;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("integration")
@Transactional
class AuthUserIntegrationIT {
    private static final String USERS = "/api/admin/users";
    private static final String ME = "/api/auth/me";
    private static final String DEMO_PASSWORD = "123456";
    @Autowired MockMvc mvc;
    @Autowired ObjectMapper json;
    @Autowired JdbcTemplate jdbc;

    private JsonNode request(MockHttpServletRequestBuilder req, String token, JsonNode body, int expected) throws Exception {
        if (token != null) req.header("Authorization", "Bearer " + token);
        if (body != null) req.contentType("application/json").content(json.writeValueAsBytes(body));
        byte[] response = mvc.perform(req).andExpect(status().is(expected)).andReturn().getResponse().getContentAsByteArray();
        return json.readTree(response);
    }

    private ObjectNode credentials(String username, String password) {
        return json.createObjectNode().put("username", username).put("password", password);
    }

    private String login(String username, String password) throws Exception {
        return request(post("/api/auth/login"), null, credentials(username, password), 200).at("/data/token").asText();
    }

    private ObjectNode profile() {
        return credentials("phase5user", "samplePass").put("name", "林同学")
                .put("affiliation", "食品质量研究室").put("role", "STUDENT");
    }

    @Test void dashboardLinksFilterRecordsByTheCorrectStatusType() throws Exception {
        String admin = login("admin", DEMO_PASSWORD);
        JsonNode repairs = request(get("/api/admin/repairs").param("statuses", "OPEN,IN_PROGRESS")
                .param("size", "1"), admin, null, 200).get("data");
        int active = jdbc.queryForObject("SELECT COUNT(*) FROM repair_ticket WHERE status IN ('OPEN','IN_PROGRESS')", Integer.class);
        assertEquals(active, repairs.get("total").asInt());
        assertEquals(1, repairs.get("records").size());
        JsonNode bookings = request(get("/api/admin/reservations").param("statuses", "IN_USE"), admin, null, 200).get("data");
        assertEquals(jdbc.queryForObject("SELECT COUNT(*) FROM reservation WHERE status='IN_USE'", Integer.class).intValue(),
                bookings.get("total").asInt());
        jdbc.update("UPDATE reservation SET booking_date=CURRENT_DATE - INTERVAL 1 DAY,status='IN_USE' WHERE id='r-1001'");
        JsonNode current = request(get("/api/admin/reservations").param("inUseNow", "true"), admin, null, 200).get("data");
        int dashboardCount = request(get("/api/admin/dashboard/summary"), admin, null, 200).at("/data/inUseNow").asInt();
        assertEquals(dashboardCount, current.get("total").asInt());
        for (JsonNode row : current.get("records")) assertNotEquals("r-1001", row.get("id").asText());
        request(get("/api/admin/repairs").param("statuses", "APPROVED"), admin, null, 400);
    }

    @Test void loginRotationExpiryAndLogoutRejectOldSessions() throws Exception {
        request(post("/api/auth/login"), null, credentials("student", "wrong-pass"), 401);
        String first = login("student", DEMO_PASSWORD);
        String second = login("student", DEMO_PASSWORD);
        assertNotEquals(first, second);
        request(get(ME), first, null, 401);
        JsonNode user = request(get(ME), second, null, 200).get("data");
        assertEquals("STUDENT", user.path("role").asText());
        assertFalse(user.has("passwordHash"));
        assertFalse(user.has("tokenHash"));
        jdbc.update("UPDATE sys_user SET token_expires_at = CURRENT_TIMESTAMP - INTERVAL 1 MINUTE WHERE username='student'");
        request(get(ME), second, null, 401);
        String third = login("student", DEMO_PASSWORD);
        request(post("/api/auth/logout"), third, null, 200);
        request(get(ME), third, null, 401);
    }

    @Test void adminRoutesEnforceIdentityAndValidateInputs() throws Exception {
        request(get(USERS), null, null, 401);
        String student = login("student", DEMO_PASSWORD);
        request(get(USERS), student, null, 403);
        request(post(USERS), student, profile(), 403);
        String admin = login("admin", DEMO_PASSWORD);
        request(get(USERS).param("size", "101"), admin, null, 400);
        request(post(USERS), admin, profile().put("affiliation", ""), 400);
        request(delete(USERS + "/no-such-user"), admin, null, 404);
    }

    @Test void organizationSearchCombinesWithRoleStatusAndPagination() throws Exception {
        String admin = login("admin", DEMO_PASSWORD);
        request(post(USERS), admin, profile(), 200);
        request(post(USERS), admin, profile().put("username","phase5admin").put("role","ADMIN"), 200);
        request(post(USERS), admin, profile().put("username","phase5disabled").put("enabled",false), 200);
        JsonNode page = request(get(USERS).param("keyword"," 食品质量 ").param("enabled","true")
                .param("role","STUDENT").param("size","1"), admin, null, 200).get("data");
        assertEquals(1, page.get("total").asInt());
        assertEquals("phase5user", page.at("/records/0/username").asText());
        assertEquals(0, request(get(USERS).param("keyword","食品质量").param("size","1").param("page","4"),
                admin, null, 200).at("/data/records").size());
    }

    @Test void createEditAndDeleteRetainHistoricalIdAndInvalidateSession() throws Exception {
        String admin = login("admin", DEMO_PASSWORD);
        ObjectNode input = profile();
        String id = request(post(USERS), admin, input, 200).at("/data/id").asText();
        assertEquals("用户名已被使用", request(post(USERS), admin, input, 409).get("message").asText());
        String session = login("phase5user", "samplePass");
        input.remove("password");
        request(put(USERS + "/" + id), admin, input.put("role","ADMIN").put("name","林老师"), 200);
        request(get(ME), session, null, 401);
        JsonNode me = request(get(ME), login("phase5user", "samplePass"), null, 200).get("data");
        assertEquals("林老师", me.path("name").asText());
        assertEquals("ADMIN", me.path("role").asText());
        request(delete(USERS + "/" + id), admin, null, 200);
        request(post("/api/auth/login"), null, credentials("phase5user", "samplePass"), 401);
        assertEquals(0, request(get(USERS).param("keyword","phase5user"), admin, null, 200).at("/data/total").asInt());
        assertEquals(1, jdbc.queryForObject("SELECT deleted FROM sys_user WHERE id=?", Integer.class, id).intValue());
    }

    @Test void disableEnableAndPasswordResetRevokeAccess() throws Exception {
        String admin = login("admin", DEMO_PASSWORD);
        String id = request(post(USERS), admin, profile(), 200).at("/data/id").asText();
        String session = login("phase5user", "samplePass");
        String endpoint = USERS + "/" + id;
        request(patch(endpoint + "/status"), admin, json.createObjectNode().put("enabled",false), 200);
        request(get(ME), session, null, 401);
        request(post("/api/auth/login"), null, credentials("phase5user", "samplePass"), 401);
        request(patch(endpoint + "/status"), admin, json.createObjectNode().put("enabled",true), 200);
        request(get(ME), session, null, 401);
        String fresh = login("phase5user", "samplePass");
        request(post(endpoint + "/reset-password"), admin, json.createObjectNode().put("password","newSample"), 200);
        request(get(ME), fresh, null, 401);
        request(post("/api/auth/login"), null, credentials("phase5user", "samplePass"), 401);
        request(get(ME), login("phase5user", "newSample"), null, 200);
    }

    @Test void adminCannotRemoveOwnPrivileges() throws Exception {
        String admin = login("admin", DEMO_PASSWORD);
        String id = request(get(ME), admin, null, 200).at("/data/id").asText();
        String self = USERS + "/" + id;
        request(patch(self + "/status"), admin, json.createObjectNode().put("enabled",false), 409);
        request(put(self), admin, profile().put("username","admin"), 409);
        request(delete(self), admin, null, 409);
        request(get(USERS), admin, null, 200);
    }
}
