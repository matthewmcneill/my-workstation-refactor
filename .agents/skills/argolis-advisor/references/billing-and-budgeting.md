# Argolis Billing and Budgeting Rules

This file outlines the rules and expectations regarding billing limits, permissions, and budget requests in Argolis.

## 1. Budget Limits and Exceeding Budgets
*   **Standard Budget:** The standard Argolis budget allocation is typically $2,500 USD per quarter (or equivalent local currency depending on the user's region/tier).
*   **Budget Exceeded:** If a user exceeds their allocated budget (e.g., spending $3,200 when the limit is $2,500), they will get an email stating they have exceeded their budget. Their billing account is NOT automatically closed. However, to continue using their Argolis environment, they need to request approval for additional funds via `go/argolis`.
*   **Billing Suspension:** If a billing account is suddenly suspended or closed, it is almost always due to a security incident or a policy violation (where an AutoVM vulnerability was ignored), *not* simply because of exceeding the budget limit. Modifying IAM governance roles will also result in immediate billing suspension.

## 2. Billing Permissions and Roles
*   **No Native Billing Admin:** Argolis users do NOT have the GCP-native `Billing Account Administrator` role.
*   **Argolis Billing Permissions:** Users are granted the necessary billing permissions to use all GCP products and services (including Cloud Marketplace orders and subscriptions) implicitly through the `go/argolis` onboarding and identity provisioning process.
*   **Project Attachment:** Any Argolis user is allowed to create projects with billing attached. There is no waiting period (e.g., waiting 6 months) and no need to request a new billing account for each new project. The user simply attaches their centralized Argolis billing account to the new project.

## 3. Cost Estimations
When requesting usage of high-cost services or Third-Party Clouds (AWS/Azure), the user must provide a rigorous cost estimation based on their proposed architecture to ensure it fits within their available Argolis budget allocation.
