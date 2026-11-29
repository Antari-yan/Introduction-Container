# Deploying applications
A comparable application deployment to the [compose example](../../compose-files/docker-compose.webapp-and-storage.yml)
can be found in the [kubernetes/manifests](../../kubernetes/manifests) directory:
  - A Python web frontend [example-web-app](../../kubernetes/manifests/example-web-app-deployment.yaml)
  - A [valkey](../../kubernetes/manifests/valkey-statefulset.yaml) key-value store backend
  - All individual pieces required for configuration, networking, access control, autoscaling, etc.
  - Two example [jobs](../../kubernetes/manifests/jobs.yaml)

Since the image is built locally and not in a container registry, it needs to be imported into the cluster (the nodes have their own image store):
```sh
$CR build -t example-web-app ./data/example-web-app
k3d image import example-web-app:latest -c introduction
```

Create the `Namespace` and switch the current context to it, so the following commands do not need `-n example-web-app`:
```sh
kubectl apply -f kubernetes/manifests/example-web-app-namespace.yaml
kubectl config set-context --current --namespace=example-web-app
```

The web app and valkey share a password from a `Secret`, which is created out-of-band so it never lands in Git:
```sh
echo "$(openssl rand -base64 24)" > data/valkey-password
kubectl create secret generic valkey-credentials --from-file=password=data/valkey-password
```

Deploy the whole application with a single command:
```sh
kubectl apply -f kubernetes/manifests/
```
Every object created will be explained in its own section.

Watch it come up and reach it through a port-forward:
```sh
kubectl get pods
kubectl rollout status deployment/example-web-app

kubectl port-forward svc/example-web-app 8081:8080
# In another shell:
curl http://localhost:8081
# <h1>Hello from Kubernetes</h1> ... viewed N times.
```

> [!NOTE]  
> Access through the `Ingress` over HTTPS is wired up later once [cert-manager](custom-resources-and-operators.md#self-signed-certificates-with-cert-manager) is installed.  
> A `port-forward` works immediately for testing and is independent of `Ingress` and `NetworkPolicies`.

Inspect and debug a `pod` like a standalone container:
```sh
POD=$(kubectl get pods -l app=example-web-app -o jsonpath='{.items[0].metadata.name}')
kubectl logs $POD
kubectl exec -it $POD -- /bin/sh
```

> [!NOTE]  
> Unlike with compose deployments, there is no `depends_on` logic.  
> For that use `initContainers`, let the pod retry commands/connections and/or
> use Probes to let the pod restart until it "works".  
> `metadata.finalizers` can be used to block deletion until a controller has done its cleanup.
