# Contract sources

The preview compiles 33 native operations from Alibaba Cloud Sandbox/2026-08-20. The supplied SbxGW 0.1.0-draft contract defines another eight Sandbox and five Template interfaces. The preview adapts seven of those Sandbox interfaces to the current service. The five Template interfaces and L4 endpoint allocation raise `PreviewUnsupportedError`.

Custom domains, standalone resource group and tag management, metrics and resource usage belong to the corresponding POP APIs. A retained operation keeps its own POP fields, including resource group IDs, tags and the usage returned by a quota query.

The supplied control file has SHA-256 `d3c4dbfab68d91d7587c86bb3176f34937147ffdf5be26659ba6af9552bb8020`. The user-edited design records the envd 0.6.1 data attachment and its 26 HTTP operations. Base E2B 2.51.0 is the SDK signature baseline. See [data operations](../docs/data.md) and [generator instructions](../scripts/README.md).

[Official native metadata](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json) · [E2B 2.51.0](https://pypi.org/project/e2b/2.51.0/)
