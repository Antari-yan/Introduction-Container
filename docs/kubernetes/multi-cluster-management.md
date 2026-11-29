# Multi-cluster management
A major strength of Kubernetes over plain Docker is that its declarative API scales to whole fleets of clusters and applications, managed the same way as any other object.

Cluster lifecycle (provisioning and managing the clusters themselves):
  - [Cluster API (CAPI)](https://github.com/kubernetes-sigs/cluster-api): Manages clusters as Kubernetes objects (`Cluster`, `Machine`, ...) from a central management cluster,
    provisioning downstream clusters on many infrastructures.  
    It is itself a set of operators.
    And through [`ClusterResourceSet`](https://cluster-api.sigs.k8s.io/tasks/experimental-features/cluster-resource-set) objects it is possible to
    automatically apply a set of manifests (selected by cluster labels) to newly created clusters, e.g. to install a CNI or base add-ons so a fresh cluster comes up ready to use.
