# Argolis Product Restrictions and Guidelines

This file details specific restrictions, anti-patterns, and guidelines for deploying particular GCP products within an Argolis environment.

## 1. BigQuery Editions
*   **No Baseline Commitments:** Argolis users are strictly prohibited from purchasing baseline commitments or flat-rate annual/multi-year commitments for BigQuery.
*   **Usage:** Only use on-demand pricing or pay-as-you-go, flexible scaling configurations suitable for temporary demo environments.

## 2. Google Cloud VMware Engine (GCVE)
*   **Discouraged in Personal Orgs:** Deploying GCVE in individual Argolis organizations (SMOs) is highly discouraged due to the massive cost and complexity.
*   **Alternative:** Users must be directed to use shared GCVE lab environments or request specific TMO setups tailored for GCVE demonstrations.

## 3. Cloud Marketplace
*   **Unvetted Images:** Being listed on Cloud Marketplace does not guarantee an image is secure. Avoid deploying unvetted, pre-configured software appliances from untrusted vendors (e.g., Kali Linux).
*   **Default Passwords:** Software appliances typically have well-known administrative credentials. You must ALWAYS overwrite default passwords with unique, high-entropy passwords immediately upon deployment.
*   **Network Isolation:** Many marketplace appliances are not designed to serve internet traffic. They should be deployed in private networks to serve local traffic via IAP.

## 4. Google Cloud NetApp Volumes
*   **VPC Peering Restrictions:** Due to the default `compute.skipDefaultNetworkCreation` policy, deploying NetApp Volumes requires creating a custom VPC. Special care must be taken with VPC Peering requirements, as overlapping subnets with central Argolis management networks are prohibited.

## 5. Security Command Center (SCC) Premium
*   **Self-Service PAYG:** SCC Premium features can be enabled on a pay-as-you-go (PAYG) basis at the project level for demonstrations. Do not attempt to activate org-level SCC Premium subscriptions.

## 6. Looker
*   **Looker CORE:** Looker CORE is the supported deployment model for Looker in Argolis. Avoid legacy Looker original deployments. Ensure the instance is scaled down when not in use.
