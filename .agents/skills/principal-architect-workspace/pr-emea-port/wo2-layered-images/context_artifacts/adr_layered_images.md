# Architecture Decision Records: Layered Images

- Built two new layered images (`agy-workstation` and `claude-workstation`) extending the `ce-workstation` image.
- We used Docker's `ARG BASE_IMAGE` pattern to allow dynamic base image assignment, facilitating automated builds across environments.
- Maintained strict separation between the base `ce-workstation` and the layered additions to prevent monolithic image bloat.
