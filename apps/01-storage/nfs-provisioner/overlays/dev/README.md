# Dev storage capability contract

The development NFS provisioner publishes the same six public StorageClass
names as production:

| Name | Lifecycle | Production implementation | Development implementation |
| --- | --- | --- | --- |
| `storage-rwo-delete` | Delete | TrueNAS CSI iSCSI/ext4 | NFS directory |
| `storage-rwo-retain` | Retain | TrueNAS CSI iSCSI/ext4 | NFS directory |
| `storage-rwo-xfs-delete` | Delete | TrueNAS CSI iSCSI/XFS | NFS directory |
| `storage-rwo-xfs-retain` | Retain | TrueNAS CSI iSCSI/XFS | NFS directory |
| `storage-rwx-delete` | Delete | TrueNAS CSI NFS | NFS directory |
| `storage-rwx-retain` | Retain | TrueNAS CSI NFS | NFS directory |

The `xfs` names express the production filesystem capability required by a
workload. NFS exports are not block devices and cannot be formatted as XFS, so
the development variants intentionally carry metadata annotations declaring
`filesystem-intent=xfs` and `dev-storage-implementation=nfs-directory`.

All classes are non-default. Development uses `Immediate` binding because the
single NFS provisioner has no topology-sensitive block attachment phase.