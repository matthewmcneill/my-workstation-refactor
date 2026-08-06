---
name: rest-api-designer
description: Guidance and best practices for designing, documenting, and implementing production-grade REST APIs in Node.js/TypeScript or Python services.
---

# REST API Design Skill

This skill provides guidelines and patterns for designing consistent, scalable, and secure REST APIs for full-stack web applications.

## Key Principles

1. **Resource-Oriented Naming**:
   - Use plural nouns for resource endpoints: `/api/v1/users`, `/api/v1/orders`.
   - Use sub-resources for nested entities: `/api/v1/users/{userId}/orders`.

2. **HTTP Methods & Status Codes**:
   - `GET`: Retrieve resource(s) (200 OK, 404 Not Found).
   - `POST`: Create a resource (201 Created).
   - `PUT` / `PATCH`: Full / Partial update (200 OK, 204 No Content).
   - `DELETE`: Remove a resource (200 OK, 204 No Content).

3. **Standard Error Schema**:
   ```json
   {
     "error": {
       "code": "VALIDATION_ERROR",
       "message": "Invalid email address format.",
       "details": [
         { "field": "email", "issue": "Must be a valid RFC 5322 email" }
       ]
     }
   }
   ```

4. **Pagination & Filtering**:
   - Query parameters: `?page=1&limit=20&sort=-createdAt&status=active`.
