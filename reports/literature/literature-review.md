# Literature review

This review summarises the background to the original application. The final section discusses the revised ranking and profiling experiments. See the [bibliography](references.md) for the source details.

The review brings together primary research on profiling, preparation, relational processing and automated visualisation, with technical documentation for the particular libraries used. It is a focused review, not a systematic search. Sources are compared by the problem addressed, the form of automation, the evidence used to evaluate it and the implication for AutoSpark. Research contributes conceptual and methodological grounding; documentation establishes API and runtime behaviour. Later sources are used to analyse the work retrospectively, without asserting that each was consulted before implementation.

## Profiling as metadata rather than automatic understanding

Abedjan, Golab and Naumann (2015) classify data profiling as extracting metadata, ranging from types, null counts and distinct values to multi-column dependencies. This locates AutoSpark's contribution more precisely than the broad label automated analytics. Its profiles implement a selected set of descriptive statistics and repeated-row checks, not dependency discovery or a complete data-quality assessment. The distinction matters when choosing acceptance criteria: a correct missing count establishes one defined property, while a real-world quality judgement may require rules unavailable in the CSV.

The same survey separates the computational challenge of obtaining metadata from the challenge of interpreting it (Abedjan, Golab and Naumann, 2015). AutoSpark responds by keeping detected properties visible before cleaning. A zero duplicate count does not establish unique real-world entities, and an inferred numerical type does not establish a meaningful measure. This is the basis for retaining the original dataset and requiring explicit transformation choices. It also limits what the narrative module can claim: it can summarise observed metadata without validating the source's meaning.

## Processing engines and the local setting

Apache Spark supports local execution as well as cluster deployment. Its version 4.0.2 documentation lists support for Java 17 or 21 and Python 3.9 or later, and describes local[N] execution using N threads (Apache Software Foundation, n.d.a). AutoSpark uses local[2], Python 3.12 and Java 21. This configuration supports a reproducible development environment; it does not reproduce a distributed cluster.

Pandas provides in-memory analytics, and its documentation discusses the difficulty of datasets exceeding available memory and the effects of intermediate copies (pandas development team, n.d.). This motivates considering alternative processing architectures, but it does not establish a Spark speed advantage. A fair decision also requires measured workload costs. AutoSpark therefore includes a Pandas comparison and retains results that favour Pandas.

Spreadsheet comparison is scoped to workflow and inspectability. Wrangler's motivation includes repetitive data-preparation work and its design makes transformations reviewable (Kandel et al., 2011). AutoSpark supplies a constrained alternative for selected operations: a plan identifies the choices and a second profile exposes changed counts. This does not establish that spreadsheets cannot record transformations, that AutoSpark supports more data, or that a particular row limit determines the best tool. No spreadsheet workload is timed. The empirical comparator is Pandas, and its result addresses the engine question rather than a claim about Excel usability or capacity.

## Automated visualisation and user control

Show Me integrates automatic presentation choices into Tableau and treats the flow of visual analysis as an important interface concern (Mackinlay, Hanrahan and Stolte, 2007). This provides a precedent for making chart assistance part of interaction rather than treating a generated chart as a complete analytical answer. AutoSpark adopts a smaller rule set and exposes why each candidate was suggested.

Voyager presents a gallery of automatically recommended charts and supports mixed-initiative exploration. Its authors report broader variable coverage in a comparison with a manual specification tool (Wongsuphasawat et al., 2016). That result concerns Voyager and cannot be transferred to AutoSpark. This motivates evaluation of whether recommendations help users explore useful variables and whether the software executes the intended rules.

Show Me and Voyager place assistance inside an analytical interaction, but the scope of automation differs. The former helps construct views within Tableau, while the latter broadens exploration through a gallery. AutoSpark presents a smaller list based on inferred type, variation and cardinality. This makes eligibility inspectable, yet its original file-order selection is not a relevance ranking. The comparison identifies useful omissions and inappropriate suggestions as complementary evaluation criteria. Producing more charts would not by itself establish better assistance.

## Interactive transformation and review

Wrangler combines direct manipulation with suggested transformations and previews, and provides a history through which users can inspect and revise transformations (Kandel et al., 2011). It offers a stronger model of interactive preparation than a fixed collection of cleaning buttons. AutoSpark uses a simpler immutable plan: selected row removal, mean or median filling, then deduplication. This narrows expressiveness but makes the chosen order reproducible. The comparison motivates showing the applied plan and replacement values alongside the cleaned profile. It also identifies a remaining weakness: AutoSpark does not provide Wrangler's general transformation history or semantic-type system. The relevant design principle is inspectable transformation; the project's usability still needs its own evidence.

Rahm and Do (2000) organise cleaning around analysing data, defining transformations and verifying their effects. This provides a useful interpretation of AutoSpark's profile-plan-reprofile sequence. Its equality-based duplicate count concerns parsed rows, rather than discovering differently represented records referring to one entity. The distinction prevents deduplication being described as a general data-integration capability. The research also does not determine AutoSpark's particular missing-value policy or establish that filling is appropriate; those remain bounded implementation choices exposed to the user.

## Statistical screening and interpretation

The NIST statistical handbook defines interquartile-range inner fences at Q1 minus 1.5 times IQR and Q3 plus 1.5 times IQR, and advises investigating unusual observations before removing them (NIST/SEMATECH, n.d.). AutoSpark uses that fence formula for potential-outlier flags. Its minimum sample size, identifier exclusions and exact Spark percentile convention are separate implementation choices, not requirements taken from NIST.

## Relational processing and the choice of abstraction

Armbrust et al. (2015) describe Spark SQL as an integration of relational processing with Spark's procedural APIs. Their DataFrame abstraction allows operations to be expressed declaratively and evaluated lazily, while the Catalyst optimiser provides an extensible framework for query optimisation. This supports the choice of DataFrame expressions in AutoSpark: counting, grouping and filtering can be described through a coherent processing API. The paper provides an architectural foundation rather than a benchmark prediction for this project. Its reported system and workloads differ from the present version, hardware and CSV task, so its performance results cannot be substituted for local measurements.

Lazy evaluation has a direct experimental consequence: constructing an expression is not the same as completing its result. The AutoSpark benchmark materialises counts and aggregates inside the measured workload. The application also manages a temporary file until its Spark actions finish. These are design implications of the execution model, not evidence that the optimiser necessarily makes the local application faster. The timing results test that latter question under the recorded workload and configuration.

## Comparing deterministic, constraint-based and learned recommendations

Draco models visualisation design knowledge as constraints, including soft constraints whose weights can be learned from experimental evidence. The authors present an extensible, testable representation and implement it using Answer Set Programming (Moritz et al., 2019). Its relevance is the separation of design knowledge from the mechanics of producing a chart. AutoSpark instead places a small collection of eligibility conditions directly in Python functions. This is easier to trace in the current prototype, but adding competing preferences can make procedural conditions harder to maintain. Draco therefore suggests a future representation strategy; the project has not implemented its solver, knowledge base or learned weights.

VizML provides a different approach by learning visualisation design choices from dataset-visualisation pairs. Hu et al. (2019) investigate choices including chart type and axis assignment and use a crowdsourced benchmark to assess predictions of consensus visualisation type. This establishes that recommendation can be framed as a learned prediction task, but the evaluation target remains important: predicting a commonly chosen design is not identical to proving that a chart answers a particular user's question. AutoSpark has no training corpus or fitted model and cannot claim comparable predictive accuracy. The comparison clarifies why its contribution should be described as deterministic assistance and assessed with explicit suitability criteria.

The design alternatives imply different evidence requirements. Direct Python rules make eligibility conditions and explanations traceable; constraints allow design knowledge and preferences to be modelled separately; learned prediction requires a training corpus, labels and validation. AutoSpark uses direct rules because its five chart families fit a bounded, testable implementation. That choice favours inspection and feasibility while sacrificing task-sensitive ranking and learned preference weights. Draco and VizML are therefore comparison points in the research argument, not components claimed to be implemented in the code.

## Exploration, relevance and the role of the analyst

Voyager 2 combines manual specification with related recommendations and wildcard fields to support both broad exploration and focused questions. Its controlled study reports increased field coverage compared with a traditional specification tool (Wongsuphasawat et al., 2017). This highlights a limitation of simply generating many candidates: broad coverage and task relevance are different goals. The earlier AutoSpark mode used file order. The revision allows the user to nominate a field and task before ranking candidates. Whether those controls improve relevance remains an empirical question.

## CSV interpretation and data-quality definitions

Spark's CSV documentation exposes configurable behaviour for headers, delimiters, quoting, parsing modes and schema inference (Apache Software Foundation, n.d.b). The presence of these options matters because CSV is not a complete data model: the file contains text fields, while an analytics application must decide how those fields become values. AutoSpark narrows the accepted dialect and validates record shape before loading. This reduces ambiguity for the prototype but also excludes files that other readers could accept with different options. Rejection can therefore mean outside the supported input contract, rather than evidence that a user's file is universally invalid.

Data-quality indicators likewise require operational definitions. A blank field, a string containing spaces and a numerical NaN are counted as missing under the implemented policy. A literal text value such as unknown is not automatically equivalent to those cases. The distinction makes counts reproducible and avoids silently deleting a potentially meaningful category. It also means that zero detected missing cells is a statement about the selected policy, not proof that every observation is complete or correct. This interpretation is particularly important when data comes from systems that encode missingness through special numbers or domain-specific labels.

The outlier screen illustrates why a profiling result needs interpretation. The same unusually large amount may be a transcription error or a legitimate exceptional payment. Applying the established IQR fence formula gives a repeatable rule (NIST/SEMATECH, n.d.); it does not supply a domain judgement. AutoSpark retains flagged observations and reports the thresholds. Its minimum of four finite observations and its identifier-name exclusions are additional prototype policies. Their purpose is to avoid some uninformative calculations, but four values do not guarantee a stable distributional assessment, and a name cannot establish a variable's semantic role.

## Evidence gaps and implications for the artefact

The reviewed systems do not establish that profiling and visualisation have never been integrated elsewhere. The justification is a focused implementation study: preserve the connection between observed metadata, selected transformations and visual output in a bounded local workflow. Research on preparation and exploration identifies why that connection matters, while the artefact makes the design concrete. Its originality is limited to the particular integration and assessment; the available evidence does not establish a general advance over commercial analytics tools.

Four requirements follow from the comparison. For RQ1, profiling and cleaning need explicit value definitions and a reproducible transformation order. For RQ2, suggestions need to disclose their variables, aggregation and display limits, while retaining user control over meaning. For RQ3, the execution model requires completed Spark actions inside the measured workload and startup reported separately. For RQ4, usefulness needs task-based human evidence beyond numerical and interface tests. These requirements connect the review to the architecture and evaluation rather than treating the literature as a separate catalogue of technologies.

*Table 1: Comparison of research approaches and implications for AutoSpark*

| Research | Approach and evidence | Application or boundary |
| --- | --- | --- |
| Abedjan et al. (2015) | Survey of profiling tasks, including metadata and dependencies. | Supports selected descriptive profiles; no dependency discovery implemented. |
| Armbrust et al. (2015) | DataFrame relational API, lazy execution and optimiser evaluation. | Supports pipeline abstraction and completed-action timing; performance must be measured locally. |
| Rahm and Do (2000) | Analysis, transformation definition and verification of data cleaning. | Grounds profile-plan-reprofile; exact row equality is not entity resolution. |
| Kandel et al. (2011) | Interactive transformations, previews and histories; user study. | Supports inspectable cleaning; AutoSpark has a simpler fixed plan. |
| Mackinlay et al. (2007) | Automatic presentation integrated with Tableau interaction. | Supports user-controlled chart assistance; Tableau engine is not reproduced. |
| Wongsuphasawat et al. (2016; 2017) | Recommended-view browsing and partial specification; exploration studies. | Motivates suitability/user evaluation; file-order candidates do not model task intent. |
| Moritz et al. (2019) | Constraint-based design knowledge and learned preferences. | Alternative representation; no ASP solver or learned weights implemented. |
| Hu et al. (2019) | Learned chart/encoding choices with held-out and crowd evaluation. | Alternative ML approach; no training corpus or fitted model implemented. |

## Comparing ranking and profiling

[CompassQL](https://idl.uw.edu/papers/compassql) separates enumeration, ranking and grouping. The [revision](../comparison/README.md) fixes encodings to isolate field choice. An effectiveness score that ties within a family leaves that choice to a secondary rule. AutoSpark can use completeness instead, but choosing a fully recorded year over a biological measurement illustrates why the user still needs field control. The [penguin data](https://allisonhorst.github.io/palmerpenguins/) also expose the difference between literal blanks and missing codes. Comparison with [YData Profiling](https://pypi.org/project/ydata-profiling/4.18.4/) makes the counting conventions explicit. These software checks cannot measure judgement or understanding.
