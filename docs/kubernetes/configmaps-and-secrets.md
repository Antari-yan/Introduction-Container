# ConfigMaps and Secrets
A `ConfigMap` holds non-confidential configuration, a `Secret` holds sensitive data (only `base64` encoded, not encrypted).  
Both store data as key-value pairs and can be injected into pods as environment variables or mounted as files.

The web app reads its `GREETING` from [example-web-app-configmap.yaml](../../kubernetes/manifests/example-web-app-configmap.yaml)
(mounted as a file into `/etc/example-web-app/conf.d` and re-read on every request)
and its `VALKEY_PASSWORD` from the `valkey-credentials` `Secret` (injected with `secretKeyRef`).

Change the value for `data.GREETING`:
  - With `vi`:
    ```sh
    kubectl edit configmap example-web-app-config
    ```
  - With `nano`:
    ```sh
    KUBE_EDITOR=nano kubectl edit configmap example-web-app-config
    ```

Since the file containing the `GREETING` is re-read on every request, a restart of the pod is not required.  
But the capability to re-read this needs to be implemented in the application directly,
like looking it up on every request or reloading the file every x seconds.  
Otherwise the pod needs to be restarted when it is changed.

Repeat until the new greeting shows up (this can take up to about a minute):
```sh
curl http://example-web-app.k3d.localhost:8080
```

A `Secret` is created the same way the `valkey-credentials` one was during the application deployment:
```sh
# From files
echo "$(openssl rand -base64 24)" > data/valkey-password
kubectl create secret generic valkey-credentials --from-file=password=data/valkey-password

# Or from literals
kubectl create secret generic valkey-credentials --from-literal=password="$(openssl rand -base64 24)"
```

> [!IMPORTANT]  
> `--from-file` keeps the file content verbatim, including a trailing newline, which sometimes can lead to failing authentication.  

valkey and the web app read the password from an environment variable once at startup.  
To change it, replace the existing `Secret` and restart both:
```sh
kubectl create secret generic valkey-credentials --from-literal=password="$(openssl rand -base64 24)" \
  --dry-run=client -o yaml | kubectl replace -f -
kubectl rollout restart statefulset/valkey
kubectl rollout restart deployment/example-web-app
kubectl rollout status statefulset/valkey
kubectl rollout status deployment/example-web-app
curl http://example-web-app.k3d.localhost:8080
```

> [!TIP]  
> Changes can be applied automatically:
>   - Mount the `ConfigMap`/`Secret` as a volume (without `subPath`).  
>     The kubelet updates the files automatically and the application only has to re-read them.  
>     This would allow changes without a restart.
>   - Use [Stakater Reloader](https://github.com/stakater/Reloader),
>     which uses annotations to automatically trigger a rolling update of a workload whenever a referenced `ConfigMap` or `Secret` changes.

> [!NOTE]  
> A `Secret` is stored `base64` encoded, not encrypted, so some additional steps can be useful:
>   - Enable [encryption at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) on the cluster (a one-time cluster setting).
>   - Use the [External Secrets Operator](https://github.com/external-secrets/external-secrets) to pull secrets from an external store like
>     [HashiCorp Vault](https://github.com/hashicorp/vault).
