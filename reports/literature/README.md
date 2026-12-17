# Literature

Research context for AutoSpark Analytics: Spark processing, data profiling and cleaning, chart assistance, related visualisation systems and design-science methods.

- [Literature review](literature-review.md): synthesis and connection to the implemented system.
- [References](references.md): 18 earlier entries plus three comparison sources, including the project’s technical documentation sources.
- [Catalogue](catalog.json): bibliographic metadata, source versions and PDF integrity records for the 11 papers below.

## Core papers

These five papers cover the main technical and design foundations. Their source PDFs are included for convenient reference.

| Paper | Authors and year | Role in the review | Read |
| --- | --- | --- | --- |
| Spark SQL: Relational Data Processing in Spark | Armbrust et al. (2015) | Spark DataFrames and relational execution | [PDF](papers/01-Armbrust-2015-Spark-SQL.pdf) · [Original source](https://people.eecs.berkeley.edu/~matei/papers/2015/sigmod_spark_sql.pdf) |
| Profiling relational data: a survey | Abedjan, Golab and Naumann (2015) | Column profiling and limits of metadata interpretation | [PDF](papers/02-Abedjan-2015-Profiling-Relational-Data.pdf) · [Original source](https://hpi.de/fileadmin/user_upload/fachgebiete/naumann/publications/2015/dataprofiling_main.pdf) |
| Data Cleaning: Problems and Current Approaches | Rahm and Do (2000) | Data-quality problems and bounded cleaning operations | [PDF](papers/11-Rahm-Do-2000-Data-Cleaning.pdf) · [Original source](https://cs.brown.edu/courses/csci2270/archives/2016/papers/Rahm2000DataCleaningProblemsand.pdf) |
| Wrangler: Interactive Visual Specification of Data Transformation Scripts | Kandel et al. (2011) | Reviewable transformations and a comparison with AutoSpark’s fixed cleaning plan | [PDF](papers/03-Kandel-2011-Wrangler.pdf) · [Original source](https://idl.uw.edu/papers/wrangler) |
| Show Me: Automatic Presentation for Visual Analysis | Mackinlay, Hanrahan and Stolte (2007) | Chart assistance with user control | [PDF](papers/04-Mackinlay-2007-Show-Me.pdf) · [Original source](https://www.tableau.com/research/publications/show-me-automatic-presentation-visual-analysis) |

## Related systems and research methods

These works extend the comparison and methodological discussion. Follow the original-source links for the papers.

| Paper | Authors and year | Role in the review | Read |
| --- | --- | --- | --- |
| Voyager: Exploratory Analysis via Faceted Browsing of Visualization Recommendations | Wongsuphasawat et al. (2016) | Interactive recommendation browsing and evaluation comparison | [Original source](https://idl.uw.edu/papers/voyager) |
| Voyager 2: Augmenting Visual Analysis with Partial View Specifications | Wongsuphasawat et al. (2017) | Task-guided interaction and future-work comparison | [Original source](https://idl.uw.edu/papers/voyager2) |
| Formalizing Visualization Design Knowledge as Constraints: Actionable and Extensible Models in Draco | Moritz et al. (2019) | Constraint-based alternative; not implemented in AutoSpark | [Original source](https://idl.uw.edu/papers/draco) |
| VizML: A Machine Learning Approach to Visualization Recommendation | Hu et al. (2019) | Learned recommendation alternative; not implemented in AutoSpark | [Original source](https://vizml.media.mit.edu/assets/2019-VizML-CHI.pdf) |
| Design Science in Information Systems Research | Hevner et al. (2004) | Artefact contribution and evaluation framework | [Original source](https://aisel.aisnet.org/misq/vol28/iss1/6/) |
| A Design Science Research Methodology for Information Systems Research | Peffers et al. (2007) | Design-science activities and the distinction between demonstration and evaluation | [Original source](https://zhang.ist.psu.edu/teaching/504/readings/Peffers.pdf) |

AutoSpark uses deterministic chart eligibility rules. The related systems provide comparisons rather than evidence that their algorithms or reported outcomes have been reproduced.

## Source versions and rights

The bibliography cites published works; archived PDFs may be author manuscripts or copies with covers and supplementary pages. Version notes in the [references](references.md#source-version-notes) and [catalogue](catalog.json) explain differences between publication pagination and physical PDF page counts. Access dates reproduce the project’s recorded source dates.

The five PDFs are unchanged source copies. Authorship, copyright and existing notices remain with their respective owners; inclusion does not claim ownership or apply a new licence to the papers. The literature collection does not establish when any paper was read or whether it informed implementation prospectively.
