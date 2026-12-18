# ocx-extension-rudder 

![3DOCX.org logo](./docs/_static/logo.png)
# The Open Class 3D Exchange (OCX) ocx-rudder-extension schema

## Introduction 
This is the official GitHub repository for the Open Class 3D Exchange (OCX) schema (working draft version) owned and managed by the [OCX Consortium](https://3Docx.org).  
The latest published version of the OCX schema is available from the consortium's website.

## Schema Documentation
A developer reference for implementing a reader of rudder models is available in
[docs/rudder_schema.md](docs/rudder_schema.md).

The schema documentation is generated using XMLSpy and is not tracked in the repository, see the documentation [README.md](docs/README.md).

## Changelog

See the [Changelog.md](CHANGELOG.md) for the changelog history.

## How to contribute
The schema file is maintained using an XML editor like Altova XMLSpy.
1. Installation: Simply download the schema files from the repository or clone it using git.
2. Schema updates: All schema updates shall also be documented inside the schema using the SchemaChange element.
3. Create an [Issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/creating-an-issue) or a 
[Pull](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests) request for proposed schema changes.
4. Schema versioning: The schema published version is controlled by the OCX Consortium (https://3docx.org).

Follow [the recipe on the Wiki](https://github.com/OCXStandard/OCX_Schema/wiki) on how to register an issue for the working draft of the schema


## Naive databinding
A set of Python dataclasses is generated from the schema with [xsdata](https://xsdata.readthedocs.io) when the
version is bumped. The project uses [uv](https://docs.astral.sh/uv/) for package management:

```shell
uv sync                    # create the environment
make generate              # generate the data-bindings into ocx_rudder/
make test                  # run the tests
make bump VERSION=x.y.z    # bump version (tbump), regenerate bindings, commit and tag
```

## Model conversion and validation
Rudder models written for schema 1.x can be converted to 2.0.0 and validated against the schema with the
``ocx-rudder`` command line tool (installed by ``uv sync``):

```shell
uv run ocx-rudder convert MODEL.3docx [-o OUT.3docx] [--validate]  # writes MODEL_v200.3docx
uv run ocx-rudder validate MODEL_v200.3docx [--schema XSD]          # writes MODEL_v200.validation.json
uv run ocx-rudder --help
```

``validate`` exits with 0 = valid, 1 = validation errors, 2 = cannot validate. The remote OCX schema imports are
cached in the system temp folder (``ocx-rudder-schemas``).

The converter adds default values (``Density``, rule-minimum ``UltimateStress``) where OCX 3.x requires data that the
1.x model lacks, and marks them with an XML comment in the converted model.

Schema 2.0.0 also requires the rule calculation data of a semi-spade rudder (outlines, horn, couplings, bearings,
connections with solid parts). This data does not exist in 1.x models, so a converted model is reported as invalid
until the authoring tool, or a person editing the file, adds it. See [docs/rudder_schema.md](docs/rudder_schema.md).


## OCX Public License
The OCX standard is governed by the 3Docx.org (https://3Docx.org) Consortium Members and published under the
Apache 2.0 Public License conditions (the License).

You may obtain a copy of the License at:

[LICENSE-2.0](http://www.apache.org/licenses/LICENSE-2.0)

Unless required by applicable law or agreed to in writing, the 3Docx standard and software distributed under the License
is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
The OCX Consortium is not liable to any use whatsoever of the distributed standard or software based on the standard.

See the License for the specific language governing permissions and limitations under the License.
