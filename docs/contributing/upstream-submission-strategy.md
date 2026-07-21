# Upstream Submission Strategy

## The "Internal vs. External" Philosophy
Our internal stacked Work Orders are designed for **execution velocity and blast-radius containment**. They allow safe iteration on discrete, atomic chunks of the architecture.

However, upstream maintainers do not need to see our internal execution steps. To them, granular internal tasks (e.g., "Shifting the Artifact Registry" and "Gutting CI/CD Logic") aren't separate features; they are halves of the same architectural shift. If we submit multiple granular PRs upstream, we increase their cognitive load and risk review fatigue.

## The Recommended Upstream Strategy

### Step 1: Merge Internally (The Integration Phase)
We should proceed with merging our internal stacked PRs into the internal fork's `main` branch. 
* **Merge Strategy:** Use "Rebase and Merge" or standard Merge Commits to pull these into the fork's `main`. This validates that all micro-changes integrate perfectly together.

### Step 2: Rationalize and Chunk (The Upstream Phase)
Once the fork's `main` is stable and contains all work, we should slice those changes into larger, thematic "Epic" branches to submit to the upstream repository. 

For example, the Image Decoupling project should be chunked into two major PRs:

1. **"Introduce Admin Bootstrap Phase & Setup Automation"**
   * *Contents:* Changes from early foundational PRs (e.g., extracting the Artifact Registry, setting up automated install scripts).
   * *Rationale:* Introduces the two-phase terraform approach and laying the foundation for advanced deployments.

2. **"Decouple Workstation Image CI/CD (Image Factory Pattern)"**
   * *Contents:* Changes from later workflow PRs (e.g., gutting CI/CD logic, dynamic installer script).
   * *Rationale:* Pivots the architecture to the Image Factory model and refactors the user workspace to act as a pure consumer.

## Why this approach works best
1. **Reviewer Friendly:** Upstream reviewers get to review complete, functional architectural features rather than partial states. 
2. **Clean DAG:** GitHub's UI struggles with complex stacked PRs crossing from a fork to an upstream repository. Chunking them into independent feature branches avoids routing nightmares.
3. **Bisectability:** If upstream maintainers need to revert something, they can revert an entire logical feature rather than hunting down granular Work Orders.
