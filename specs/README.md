# Contract sources

The Python control code carries compiled request and response schemas. The 33 native operations come from Alibaba Cloud Sandbox/2026-08-20. Eight target Sandbox operations and five target Template operations come from the supplied SbxGW 0.1.0-draft contract. The target routes are dated 2026-08-20; the service endpoint is a caller setting.

The SDK exposes 46 control operations across nine resources. Custom domains, resource group and tag management, metrics and resource usage use the native POP APIs. Tags, resource group IDs, registry certificate settings and quota usage remain available wherever a retained operation declares them.

The supplied control file has SHA-256 `d3c4dbfab68d91d7587c86bb3176f34937147ffdf5be26659ba6af9552bb8020`. The user-edited design records the envd 0.6.1 data attachment and its 26 HTTP operations. Base E2B 2.51.0 is the SDK signature baseline. See [data operations](../docs/data.md) and [generator instructions](../scripts/README.md).

[Official native metadata](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json) · [E2B 2.51.0](https://pypi.org/project/e2b/2.51.0/)
