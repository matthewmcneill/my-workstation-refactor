# State: Layered Images

Currently, `agy-workstation` and `claude-workstation` directories contain their respective Dockerfiles, cloudbuild configurations, startup scripts, and `install.sh` scripts. They are fully prepared for CI/CD setup or local building.

```
custom-images/
├── agy-workstation
│   ├── image
│   │   ├── Dockerfile
│   │   ├── cloudbuild.yaml
│   │   ├── plugins
│   │   │   └── .gitkeep
│   │   └── startup-scripts
│   │       ├── 302-init-agy.sh
│   │       ├── 303-fix-zsh-config.sh
│   │       └── 304-fake-zsh-history.sh
│   ├── install.sh
│   └── README.md
└── claude-workstation
    ├── image
    │   ├── Dockerfile
    │   ├── cloudbuild.yaml
    │   └── startup-scripts
    │       ├── 303-zsh-offline-config.sh
    │       └── 304-fake-zsh-history.sh
    ├── install.sh
    └── README.md
```
