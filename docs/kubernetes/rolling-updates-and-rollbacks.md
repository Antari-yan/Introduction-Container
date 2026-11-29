# Rolling updates and rollbacks
A `Deployment` updates `pods` gradually, keeping the application available during the change.

Change the image and follow the rollout:
```sh
kubectl set image deployment/example-web-app example-web-app=example-web-app:v2
kubectl rollout status deployment/example-web-app   # The deployment should be stuck with 1 out of 2 replicas updated (the image doesn't exist)
kubectl rollout history deployment/example-web-app
```

If something breaks, roll back to a previous revision:
```sh
kubectl rollout undo deployment/example-web-app
# use "--to-revision=x" to roll back to a specific version
```
