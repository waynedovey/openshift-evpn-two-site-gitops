# Contributing

1. Edit `inventory/site-a.yaml` or `inventory/site-b.yaml`.
2. Run `make render`.
3. Run `make check`.
4. Attach fabric validation and rollback evidence to the pull request.
5. Require approval from both the OpenShift platform and network-fabric owners.

Never commit credentials, BGP passwords, kubeconfigs, database secrets, or private keys.
