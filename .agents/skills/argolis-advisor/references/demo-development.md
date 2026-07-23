# Argolis Demo Development with Antigravity Starter Packs

This document outlines the standard methodologies and "Starter Pack" use cases for building, tailoring, and deploying demonstrations using Antigravity in Argolis environments. These patterns ensure compliance, security, and repeatability.

## Overview
Demo Developers utilize Antigravity, in conjunction with their Argolis user profiles, to build and tailor demonstrations. All development must adhere to the `go/argolis-default-org-policy`. 

**Pre-requisites for all workflows:**
1.  An active GCP project in your SMO.
2.  Authenticated `gcloud` CLI (`gcloud auth login` and `gcloud auth application-default login`).
3.  An Antigravity account and the Chrome Extension enabled.
4.  Access to the Cloud-GTM GitHub or the specific demo code repository.

## 1. Updating a Demo UI (Frontend Customization)
**Goal:** Redeploy an ADK-based Tech Assistant chatbot to Cloud Run with a revamped, customer-centric frontend (e.g., replicating a customer's website).
**Workflow:**
*   Provide prompts to the agent using the **Gemini 3 Flash** model.
*   **Prompt Example:** `create a replica of website https://www.customer.com/support in angular and run locally.`
*   **Prompt Example (Database):** `Analyze the readme file in tech_assistant and create a supportcase-db which is mentioned in readme file. Use account : admin@<ladp>.altostrat.com Use Project Id : {project-id}`
*   **Deployment:** Deploy services via prompts, ensuring Python FastAPI has no CORS errors. If a deployment fails, prompt the agent to analyze and redeploy.
*   **IAP Requirement:** Once deployed, the app must be secured. Prompt the agent to deploy the frontend and backend services again with Identity-Aware Proxy (IAP) authorization enabled, adding the `admin@` principal.

## 2. Changing Industry for an Existing Demo
**Goal:** Adapt an existing technical assistant into an industry-specific assistant (e.g., Car Sales Assistant) within a replicated website.
**Workflow:**
*   Clone the base demo repo.
*   Prompt the agent to modify the `prompts.py` file to transition the assistant's persona, feature new prompt scenarios, and implement specific sub-agents within `tools.py` (e.g., Sales Agent, Finance Agent).
*   **Data Source Constraint:** Explicitly instruct the agent to retrieve information *exclusively* from the target website (e.g., `https://www.carvana.com/`) without using other external sources.
*   Deploy using IAP to secure the endpoints.

## 3. Deploy GE Agent (Gemini Enterprise)
**Goal:** Deploy an ADK agent as a Cloud Run application and register the endpoint as an agent in the Gemini Enterprise Application.
**Workflow:**
*   Clone the `adk-samples` GitHub repository.
*   Open the Antigravity workspace in the specific agent folder.
*   **Prompt Example:** Instruct the agent to follow the README to deploy the ADK agent to Cloud Run, verify prompts, and then use the Discovery Engine API to register the deployed ADK agent with the Gemini Enterprise application.

## 4. Expand an Existing C2D Demo (Terraform & Blueprint)
**Goal:** Transform a basic Cloud Run deployment into an enterprise-ready, hardened architecture using the Secured Serverless Blueprint and Infrastructure-as-Code.
**Workflow:**
*   **Key Security Controls to Implement:**
    *   VPC Service Control perimeter.
    *   Sensitive data stored in Secret Manager.
    *   Cloud Audit and Data Access logs enabled.
    *   Cloud Run Ingress restricted to "Internal and XLB".
    *   Serverless VPC Access Connector configured for Cloud Run.
    *   VPC network access restricted via VPC Firewall rules.
    *   CMEK enabled from Security Project VPC service parameters.
*   **Deployment:** Use Terraform. Authenticate, set project context, and prompt the agent to update `terraform.tfvars`, initialize, and apply the `org_policy/` directory, followed by the `demo/terraform/` directory.
*   **Error Handling:** If "resource being deleted" errors (400) occur during deployment, prompt the agent to automatically increment suffixes in `.tfvars` and retry.

## 5. TF Build New Demo (Gemini Enterprise Deployment)
**Goal:** Create a new click-to-deploy Terraform structure for a Gemini Enterprise Search App tailored for Argolis environments.
**Workflow:**
*   Instruct the agent to act as a Cloud Solutions Architect.
*   **Reference Repositories:** Tell the agent to analyze `Sample_Standard_Demos` and the Public Terraform Foundation repositories (`terraform-google-modules` and `GoogleCloudPlatform`).
*   **Configuration:** Prompt the agent to configure deployment for Agent Gallery, Agent Designer, Prompt Gallery, NotebookLM, image/video generation, etc.
*   **Org Policy Mutation:** Instruct the agent to use the `org_policy` folder to mutate policies as prerequisites for deployment, explicitly considering the default Argolis org policies.
*   **Provider Note:** The deployment environment is pre-configured with the Terraform Google provider version. If Antigravity generates a `provider.tf` file or `provider "google"` block, you must instruct the agent to delete it so the system uses the default installed version.
