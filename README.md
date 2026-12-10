---
title: "Process Data from Reproducibility Service"
author: "Lars Vilhuber"
date: '2026-12-09'
output:
  html_document:
    keep_md: yes
    toc: yes
    toc_depth: 3
    toc_float: yes
editor_options:
  chunk_output_type: console
contributors:
  - Lars Vilhuber
  - Linda Wang
  - Takshil Sachdev
---



> Note: The [PDF version](https://aeadataeditor.github.io/processing-jira-process-data/README.pdf) of this document is transformed by manually printing from a browser.

## Overview

This README describes how to process data for the AEA Pre-publication Verification Service. The code constructs the analysis file from raw process data extracted from Jira using an API. The replicator should expect the code to run for approximately 2 hours.

## Data Availability and Provenance Statements

Data used originates from Jira system used by the AEA data editor and the members of his replication lab.

### Statement about Rights

- [x] I certify that the author(s) of the manuscript have legitimate access to and permission to use the data used in this manuscript.
- [x] I certify that the author(s) of the manuscript have documented permission to redistribute/publish the data contained within this replication package.

### Summary of Availability

- [x] Some data **cannot be made** publicly available.
- [x] Confidential data used are not provided as part of the public replication package.

## Details on the Data

### Raw process data

![Workflow stages](images/AEADataEditorWorkflow-20251128.png)

Raw process data from each step of the workflow is extracted from Jira using API (see Instructions to Replicators for details), and saved as `issue_history_MM-DD-YYYY.csv` (for detailed transaction-level data)

The data is not made available outside of the organization, as it contains names of replicators, manuscript numbers, and verbatim email correspondence. An anonymized version without identifying information is made available instead.

To obtain, run `programs/01_download_issues.py`. This will use the fields as specified in `data/metadata/jira-fields.xlsx`. If fields need to be updated (they are keyed on names), run `programs/00_jira_fields.py` to obtain a new CSV file, and mark the to-be-included fields with "True".

A full download of JIRA issues as of 2026 would be

```
> python3 01_download_issues.py -s 2018-01-01 -e 2024-11-30
Summary:
- Start Date: 2018-01-01
- End Date: 2024-11-30

 About to extract all issue history between these dates from https://aeadataeditors.atlassian.net.
 The output will be written to /home/rstudio/data/confidential/issue_history_2024-12-03.csv.
```



At this time, the latest extract was made 2026-12-09. 

#### Anonymized data
We subset the raw data to variables of interest, and substitute random numbers for sensitive strings. This is done by running `02_jira_anonymize.R`. The programs saves both the confidential version and the anonymized version.


``` r
source(file.path(programs,"02_jira_anonymize.R"),echo=TRUE)
```

```
## 
## > source(here::here("programs", "config.R"), echo = TRUE)
## 
## > process_raw <- TRUE
## 
## > download_raw <- TRUE
## 
## > extractday <- "2026-12-09"
## 
## > firstday <- "2025-12-01"
## 
## > lastday <- "2026-11-30"
## 
## > basepath <- here::here()
## 
## > setwd(basepath)
## 
## > jiraconf <- file.path(basepath, "data", "confidential")
## 
## > jiraanon <- file.path(basepath, "data", "anon")
## 
## > jirameta <- file.path(basepath, "data", "metadata")
## 
## > images <- file.path(basepath, "images")
## 
## > tables <- file.path(basepath, "tables")
## 
## > programs <- file.path(basepath, "programs")
## 
## > temp <- file.path(basepath, "data", "temp")
## 
## > for (dir in list(images, tables, programs, temp)) {
## +     if (file.exists(dir)) {
## +     }
## +     else {
## +         dir.create(file.path(dir))
## +     }
##  .... [TRUNCATED] 
## 
## > issue_history.prefix <- "issue_history_"
## 
## > manuscript.lookup <- "mc-lookup"
## 
## > manuscript.lookup.rds <- file.path(jiraconf, paste0(manuscript.lookup, 
## +     ".RDS"))
## 
## > assignee.lookup <- "assignee-lookup"
## 
## > assignee.lookup.rds <- file.path(jiraconf, paste0(assignee.lookup, 
## +     ".RDS"))
## 
## > jira.conf.plus.base <- "jira.conf.plus"
## 
## > jira.conf.plus.rds <- file.path(jiraconf, paste0(jira.conf.plus.base, 
## +     ".RDS"))
## 
## > jira.conf.names.csv <- "jira_conf_names.csv"
## 
## > members.txt <- file.path(jiraanon, "replicationlab_members.txt")
## 
## > jira.anon.base <- "jira.anon"
## 
## > jira.anon.rds <- file.path(jiraanon, paste0(jira.anon.base, 
## +     ".RDS"))
## 
## > jira.anon.csv <- file.path(jiraanon, paste0(jira.anon.base, 
## +     ".csv"))
## 
## > software.conf.rds <- file.path(jiraconf, "software.conf.RDS")
## 
## > software.history.csv <- file.path(jiraconf, "software_history_conf.csv")
## 
## > software.anon.base <- "software.anon"
## 
## > software.anon.rds <- file.path(jiraanon, paste0(software.anon.base, 
## +     ".RDS"))
## 
## > software.anon.csv <- file.path(jiraanon, paste0(software.anon.base, 
## +     ".csv"))
## 
## > deposits.anon.rds <- file.path(jiraanon, "deposits.anon.RDS")
## 
## > deposits.anon.csv <- file.path(jiraanon, "deposits.anon.csv")
## 
## > if (file.exists(here::here("programs", "confidential-config.R"))) {
## +     source(here::here("programs", "confidential-config.R"))
## +     message("Con ..." ... [TRUNCATED]
```

```
## Confidential config found.
```

```
## 
## > source(here::here("global-libraries.R"), echo = TRUE)
## 
## > ppm.date <- "2026-11-20"
## 
## > options(repos = paste0("https://packagemanager.posit.co/cran/", 
## +     ppm.date, "/"))
## 
## > global.libraries <- c("dplyr", "stringr", "tidyr", 
## +     "knitr", "readr", "here", "splitstackshape", "boxr", "jose", 
## +     "rmarkdown", "skimr",  .... [TRUNCATED] 
## 
## > pkgTest <- function(x) {
## +     if (!require(x, character.only = TRUE)) {
## +         install.packages(x, dep = TRUE)
## +         if (!require(x, charact .... [TRUNCATED] 
## 
## > pkgTest.github <- function(x, source) {
## +     if (!require(x, character.only = TRUE)) {
## +         install_github(paste(source, x, sep = "/"))
## +      .... [TRUNCATED] 
## 
## > results <- sapply(as.list(global.libraries), pkgTest)
## 
## > exportfile <- paste0(issue_history.prefix, extractday, 
## +     ".csv")
## 
## > if (!file.exists(file.path(jiraconf, exportfile))) {
## +     process_raw = FALSE
## +     print("Input file for anonymization not found - setting global  ..." ... [TRUNCATED] 
## 
## > if (process_raw == TRUE) {
## +     jira.conf.raw <- read.csv(file.path(jiraconf, exportfile), 
## +         stringsAsFactors = FALSE) %>% rename(ticket = .... [TRUNCATED]
```

```
## rename: renamed one variable (ticket)
```

```
## rename: renamed one variable (Software.used.other)
## mutate: new variable 'mc_number' (character) with 560 unique values and 0% NA
## mutate: changed 85 values (<1%) of 'mc_number' (0 new NAs)
## filter: no rows removed
## filter: no rows removed
## select: dropped one variable (Key.1)
## mutate: new variable 'date_created' (Date) with 204 unique values and 0% NA
##         new variable 'date_asof' (Date) with 349 unique values and 0% NA
## filter: no rows removed
## filter: no rows removed
## group_by: one grouping variable (ticket)
## slice (grouped): removed 24,999 rows (98%), 631 rows remaining (removed 0 groups, 631 groups remaining)
## ungroup: no grouping variables remain
## filter: removed all rows (100%)
## distinct: no rows removed
## Tickets excluded from report (Exclude from report = Yes): 0
## 
## anti_join: added no columns
##            > rows only in x         25,630
##            > rows only in excluded (     0)
##            > matched rows          (     0)
##            >                       ========
##            > rows total             25,630
## filter: removed all rows (100%)
## select: dropped 48 variables (RepositoryDOI, DataAccessReplicationTeam, Resolution, Agreement.signed, JournalIssueMonth, …)
## mutate: no changes
## select: dropped one variable (Sub.tasks)
## distinct: no rows removed
## Joining with `by = join_by(ticket)`
## anti_join: added no columns
##            > rows only in x             25,630
##            > rows only in placeholders (     0)
##            > matched rows              (     0)
##            >                           ========
##            > rows total                 25,630
## select: dropped 50 variables (RepositoryDOI, DataAccessReplicationTeam, Resolution, Agreement.signed, JournalIssueMonth, …)
## filter: removed 1,143 rows (4%), 24,487 rows remaining
## distinct: removed 23,927 rows (98%), 560 rows remaining
## mutate: new variable 'rand' (double) with 560 unique values and 0% NA
## mutate: new variable 'mc_number_anon' (integer) with 560 unique values and 0% NA
## select: dropped one variable (rand)
## select: dropped 50 variables (RepositoryDOI, DataAccessReplicationTeam, Resolution, Agreement.signed, JournalIssueMonth, …)
## filter: removed 10,410 rows (41%), 15,220 rows remaining
## filter: no rows removed
## filter: removed 1,185 rows (8%), 14,035 rows remaining
## distinct: removed 13,969 rows (>99%), 66 rows remaining
## mutate: new variable 'rand' (double) with 66 unique values and 0% NA
## mutate: new variable 'assignee_anon' (integer) with 66 unique values and 0% NA
## select: dropped one variable (rand)
## =============================================
## 
## Saving lookup tables for JIRA anonymization.
## 
## =============================================
## 
## Rows: 34 Columns: 2
## ── Column specification ────────────────────────────────────────────────────────
## Delimiter: ","
## chr (2): name, label
## 
## ℹ Use `spec()` to retrieve the full column specification for this data.
## ℹ Specify the column types or set `show_col_types = FALSE` to quiet this message.
## filter: no rows removed
## select: dropped one variable (label)
## left_join: added one column (mc_number_anon)
##            > rows only in x                  1,143
##            > rows only in jira.manuscripts (     0)
##            > matched rows                   24,487
##            >                               ========
##            > rows total                     25,630
## left_join: added one column (assignee_anon)
##            > rows only in x               11,595
##            > rows only in jira.assignees (     0)
##            > matched rows                 14,035
##            >                             ========
##            > rows total                   25,630
## rename: renamed one variable (reason.failure)
## rename: renamed one variable (external)
## rename: renamed one variable (subtask)
## mutate: new variable 'date_resolved' (Date) with 233 unique values and 5% NA
## mutate: new variable 'received' (character) with 2 unique values and 0% NA
## mutate: new variable 'has_subtask' (character) with 2 unique values and 0% NA
## rename: renamed one variable (External.party.name.conf)
## filter: removed 5,498 rows (21%), 20,132 rows remaining
## select: dropped 54 variables (RepositoryDOI, DataAccessReplicationTeam, Resolution, Agreement.signed, JournalIssueMonth, …)
## mutate: changed 33,339 values (62%) of 'subtask' (0 new NAs)
## select: dropped one variable (subtask)
## distinct: removed 52,323 rows (98%), 1,148 rows remaining
## filter: removed 25,569 rows (>99%), 61 rows remaining
## distinct: removed 51 rows (84%), 10 rows remaining
## Tickets without MC number kept (Update / Contact only): 10
## 
## filter: removed 1,027 rows (4%), 24,603 rows remaining
## Joining with `by = join_by(ticket)`
## anti_join: added no columns
##            > rows only in x                  24,603
##            > rows only in jira.conf.subtask ( 1,148)
##            > matched rows                   (     0)
##            >                                ========
##            > rows total                      24,603
## select: dropped 17 variables (JournalIssueMonth, JournalIssueYear, External.party.name.conf, Candidate.for.Best.Package, DatasetsIncluded, …)
## filter: removed 1,143 rows (4%), 24,487 rows remaining
## anti_join: added no columns
##            > rows only in x                  24,487
##            > rows only in jira.conf.subtask ( 1,148)
##            > matched rows                   (     0)
##            >                                ========
##            > rows total                      24,487
## select: dropped 47 variables (RepositoryDOI, DataAccessReplicationTeam, Resolution, Agreement.signed, JournalIssueMonth, …)
## =============================================
## 
## Saving anonymized and confidential JIRA data.
## 
## select: dropped 5 variables (Manuscript.Central.identifier, mc_number, Assignee, openICPSR.Project.Number, RepositoryDOI)
## =============================================
## 
## Reading back in anonymized JIRA data for checking.
```

```
## ── Data Summary ────────────────────────
##                            Values   
## Name                       jira.anon
## Number of rows             24603    
## Number of columns          34       
## _______________________             
## Column type frequency:              
##   character                29       
##   Date                     3        
##   numeric                  2        
## ________________________            
## Group variables            None     
## 
## ── Variable type: character ────────────────────────────────────────────────────
##    skim_variable                                          n_missing
##  1 Agreement.signed                                               0
##  2 As.Of.Date                                                     0
##  3 Changed.Fields                                                 0
##  4 Computing.Environment                                          0
##  5 DataAccessReplicationTeam                                      0
##  6 DataAnonymous                                                  0
##  7 DataAnonymousNDA                                               0
##  8 DataAvailabilityAccess                                         0
##  9 DataAvailabilityExclusive                                      0
## 10 DCAF_Access_Restrictions                                       0
## 11 DCAF_Access_Restrictions_V2                                    0
## 12 Eligibility.for.author.generated.reproducibility.check         0
## 13 external                                                       0
## 14 External.party.name                                            0
## 15 Journal                                                        0
## 16 MainFile                                                       0
## 17 MCRecommendation                                               0
## 18 MCRecommendationV2                                             0
## 19 MCStatus                                                       0
## 20 Non.compliant                                                  0
## 21 Original.OS                                                    0
## 22 reason.failure                                                 0
## 23 received                                                       0
## 24 Resolution                                                     0
## 25 Release.Notes.PUBLIC                                           0
## 26 Status                                                         0
## 27 ticket                                                         0
## 28 Update.type                                                    0
## 29 Linked.Issues                                                  0
##    complete_rate min max empty n_unique whitespace
##  1             1   0 167 21314       11          0
##  2             1  28  28     0    23980          0
##  3             1   3 270     0      369          0
##  4             1   0  35 16843       62          0
##  5             1   0 141 21415       11          0
##  6             1   0  62 24456        3          0
##  7             1   0   3 24527        2          0
##  8             1   0   3 21154        4          0
##  9             1   0   3 21820        4          0
## 10             1   0 172 23931       11          0
## 11             1   0 379  8354       52          0
## 12             1   0  21 21950        7          0
## 13             1   0  22     2        6          0
## 14             1   0  23 23861       25          0
## 15             1   0  21  1565       12          0
## 16             1   0   3 17353        4          0
## 17             1   0  19 24330        4          0
## 18             1   0  37 17922        6          0
## 19             1   0  12  2265        8          0
## 20             1   0  51 24510        3          0
## 21             1   0 179 18797       24          0
## 22             1   0 399 17704      151          0
## 23             1   2   3     0        2          0
## 24             1   0  21 14705       10          0
## 25             1   0  94 24485       11          0
## 26             1   4  31     0       20          0
## 27             1  11  12     0      619          0
## 28             1   0  59 24231        5          0
## 29             1   0  97 16658      190          0
## 
## ── Variable type: Date ─────────────────────────────────────────────────────────
##   skim_variable n_missing complete_rate min        max        median    
## 1 date_asof             0         1     2025-12-04 2026-12-08 2026-06-19
## 2 date_created          0         1     2025-12-04 2026-11-25 2026-05-08
## 3 date_resolved      1198         0.951 2025-12-09 2026-12-08 2026-06-10
##   n_unique
## 1      349
## 2      200
## 3      231
## 
## ── Variable type: numeric ──────────────────────────────────────────────────────
##   skim_variable  n_missing complete_rate  mean    sd p0 p25 p50 p75 p100 hist 
## 1 assignee_anon      10602         0.569  30.5  19.7  1  16  27  47   66 ▇▇▆▃▆
## 2 mc_number_anon       116         0.995 284.  164.   1 138 287 427  560 ▇▇▇▇▇
```

```
## =============================================
```

### Software used

Software used in replication packages is not part of the anonymized process data: combined with it, software combinations could re-identify deposits. `08_software_anon.R` writes a separate file, `data/anon/software.anon.RDS`, with one row per manuscript and report year (report year, checkbox values, normalized free-text values; earlier report years from `07_software_history.py`, which queries the current values, since the field was backfilled) and no link to tickets, manuscripts, journals or dates.


``` r
# python3 07_software_history.py   (earlier report years; JIRA credentials)
source(file.path(programs,"08_software_anon.R"),echo=TRUE)
```

### Publishing data

Some additional cleaning and matching, and then we write out the file


``` r
source(file.path(programs,"10_jira_anon_publish.R"),echo=TRUE)
```

Finally, we push the confidential data to Box, using the following code, which we specifically run manually:


``` bash
cd programs
R CMD BATCH 99_push_box.R
```

## Describing the Data


The anonymized data has 34 columns. 

### Variables


|name                                                   |label                                                                                                                                                                    |
|:------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|Agreement.signed                                       |Type of agreements signed by Data Editor to obtain private data                                                                                                          |
|As.Of.Date                                             |Date and time stamp of the issue transaction                                                                                                                             |
|assignee_anon                                          |Anonymized assignee name (time-varying)                                                                                                                                  |
|Changed.Fields                                         |Fields that were changed in the issue transaction                                                                                                                        |
|Computing.Environment                                  |Choose the computing environment that most closely matches your replication environment                                                                                  |
|DataAccessReplicationTeam                              |Did the replication team have or obtain access to the restricted-access data?                                                                                            |
|DataAnonymous                                          |Are some or all of the data from an anonymous source?                                                                                                                    |
|DataAnonymousNDA                                       |Was an NDA signed to obtain information about one or more of the data sources?                                                                                           |
|DataAvailabilityAccess                                 |Do the data require users to apply for access, purchase, or otherwise sign or enter into agreements to access the data?                                                  |
|DataAvailabilityExclusive                              |Are the data accessible only to the authors?                                                                                                                             |
|date_asof                                              |Date part of the issue transaction                                                                                                                                       |
|date_created                                           |Creation date of issue                                                                                                                                                   |
|date_resolved                                          |The date the issue was resolved.                                                                                                                                         |
|DCAF_Access_Restrictions                               |Category of Access Restrictions (2 categories)                                                                                                                           |
|DCAF_Access_Restrictions_V2                            |Category of Access Restrictions (4 categories)                                                                                                                           |
|Eligibility.for.author.generated.reproducibility.check |Yes if the package qualifies for author-generated reproducibility check.                                                                                                 |
|external                                               |An indicator for whether the issue required  external validation.                                                                                                        |
|External.party.name                                    |Name of the external party. Usually only institutional names.                                                                                                            |
|Journal                                                |Journal associated with an issue and manuscript. Derived from the manuscript number. Possibly updated by hand                                                            |
|MainFile                                               |Is there one or more main controller files?                                                                                                                              |
|mc_number_anon                                         |The (anonymized) number assigned by the editorial workflow system (Manuscript Central/ ScholarOne) to a manuscript. This is purged by a script of any revision suffixes. |
|MCRecommendation                                       |Decision status when the issue is Revise and Resubmit.                                                                                                                   |
|MCRecommendationV2                                     |Decision status when the issue is conditionally accepted.                                                                                                                |
|MCStatus                                               |Status of the manuscript in the editorial workflow system.                                                                                                               |
|Non.compliant                                          |An indicator for whether the issue is non-compliant for some reason.                                                                                                     |
|Original.OS                                            |Original OS, or multiple OS, used by the authors.                                                                                                                        |
|reason.failure                                         |A list of reasons for failure to fully reproduce.                                                                                                                        |
|received                                               |An indicator for whether the issue is just created and has not been assigned to a replicator yet.                                                                        |
|Resolution                                             |Resolution associated with a ticket at the end of the reproducibility check.                                                                                             |
|Release.Notes.PUBLIC                                   |Occasionally manually entered notes by the Data Editor                                                                                                                   |
|Status                                                 |Status associated with a ticket at any point in time. The schema for these has changed over time.                                                                        |
|ticket                                                 |The tracking number within the system. Project specific. Sequentially assigned upon receipt.                                                                             |
|Update.type                                            |Who initiated the need to update the replication package                                                                                                                 |
|Linked.Issues                                          |Links to other tickets, as Type:direction:ticket (e.g. Revision:out:AEAREP-123 = is a revision of AEAREP-123)                                                            |

### Lab members during this period

We list the lab members active at some point during this period. This still requires confidential data as an input.





There were a total of 61 lab members over the course of the 12 month period.

### R session info


``` r
sessionInfo()
```

```
## R version 4.6.2 (2026-10-29)
## Platform: x86_64-pc-linux-gnu
## Running under: Ubuntu 26.04.1 LTS
## 
## Matrix products: default
## BLAS:   /usr/lib/x86_64-linux-gnu/openblas-pthread/libblas.so.3 
## LAPACK: /usr/lib/x86_64-linux-gnu/openblas-pthread/libopenblasp-r0.3.32.so;  LAPACK version 3.12.0
## 
## locale:
##  [1] LC_CTYPE=en_US.UTF-8       LC_NUMERIC=C              
##  [3] LC_TIME=en_US.UTF-8        LC_COLLATE=en_US.UTF-8    
##  [5] LC_MONETARY=en_US.UTF-8    LC_MESSAGES=en_US.UTF-8   
##  [7] LC_PAPER=en_US.UTF-8       LC_NAME=C                 
##  [9] LC_ADDRESS=C               LC_TELEPHONE=C            
## [11] LC_MEASUREMENT=en_US.UTF-8 LC_IDENTIFICATION=C       
## 
## time zone: Etc/UTC
## tzcode source: system (glibc)
## 
## attached base packages:
## [1] stats     graphics  grDevices utils     datasets  methods   base     
## 
## other attached packages:
##  [1] tidylog_1.1.0           skimr_2.2.2             rmarkdown_2.32         
##  [4] jose_2.0.0              openssl_2.5.0           boxr_0.3.7             
##  [7] splitstackshape_1.4.8.1 here_1.0.2              readr_2.2.0            
## [10] knitr_1.52              tidyr_1.3.2             stringr_1.6.0          
## [13] dplyr_1.2.1            
## 
## loaded via a namespace (and not attached):
##  [1] utf8_1.2.6          sass_0.4.10         generics_0.1.4     
##  [4] stringi_1.8.9       hms_1.1.4           digest_0.6.39      
##  [7] magrittr_2.0.5      evaluate_1.0.5      fastmap_1.2.0      
## [10] rprojroot_2.1.1     jsonlite_2.0.0      purrr_1.2.2        
## [13] jquerylib_0.1.4     cli_3.6.6           rlang_1.3.0        
## [16] crayon_1.5.3        bit64_4.8.6         base64enc_0.1-6    
## [19] withr_3.0.3         repr_1.1.7          cachem_1.1.0       
## [22] yaml_2.3.12         otel_0.3.0          parallel_4.6.2     
## [25] tools_4.6.2         tzdb_0.5.0          vctrs_0.7.3        
## [28] R6_2.6.1            lifecycle_1.0.5     fs_2.1.0           
## [31] bit_4.6.0           clisymbols_1.2.0    vroom_1.7.1        
## [34] pkgconfig_2.0.3     pillar_1.11.1       bslib_0.12.0       
## [37] data.table_1.18.6.1 glue_1.8.1          xfun_0.62          
## [40] tibble_3.3.1        tidyselect_1.2.1    htmltools_0.5.9    
## [43] compiler_4.6.2      askpass_1.2.1
```

## Software Requirements
- R (last run with R 4.6.2)
  - package `here` (>=0.1)
- Python
  - module `venv`
  
Other packages will be installed automatically by the programs, as long as the requirements above are met, see [Session Info](#r-session-info).
R (last run with R r paste0(R.Version()$major, ".", R.Version()$minor))

### R packages

|Package         |Version |
|:---------------|:-------|
|dplyr           |1.2.1   |
|stringr         |1.6.0   |
|tidyr           |1.3.2   |
|knitr           |1.52    |
|readr           |2.2.0   |
|here            |1.0.2   |
|splitstackshape |1.4.8.1 |
|boxr            |0.3.7   |
|jose            |2.0.0   |
|rmarkdown       |2.32    |
|skimr           |2.2.2   |
|tidylog         |1.1.0   |

### Python packages

|Modules       |
|:-------------|
|jira>=3.8.0   |
|requests      |
|python-dotenv |
|pandas        |

### Docker
These requirements are satisfied in the Docker image created by `Dockerfile`, see [description below](#setup---1.-docker)

## Controlled Randomness
- [x] No Pseudo random generator is used in the analysis described here.

## Memory, Runtime, Storage Requirements
The code was last run successfully on GitHub Codespaces on a 2-core machine with 8GB RAM and 32GB storage. Approximate time needed to reproduce the analysis varies depending on how much data is downloaded from the Jira API. Downloading the variables listed above took approximately 5 seconds for each case.

## Description of Programs/Code
- 00_get_fields.py: Marks the to-be-extracted JIRA fields with "True" and outputs file `data/metadata/jira-fields.xlsx`
- 01_download_issues.py: Extracts raw process data from Jira using API
- 02_jira_anonymize.R: Subsets the raw data to variables of interest, and substitute random numbers for sensitive strings
- 03_lab_members.R: Outputs list of lab members active at some point during extracted period
- 04_repositories.R: Tabulates the repositories (by DOI prefix) used for deposits of completed cases; also writes `data/anon/deposits.anon.{RDS,csv}`, manuscripts of the report year by repository of the primary deposit (most recent ticket; openICPSR, World Bank, Zenodo, Harvard Dataverse, Other; counts only), and the confidential list `data/confidential/deposits_non_openicpsr.csv`
- 05_sanity_checks.R: Lists manuscripts processed and cases with fields missing for the annual report (output confidential)
- 06_jira_sanity_filters.py: Creates private Jira filters for reviewing the cases flagged by 05_sanity_checks.R
- 07_software_history.py: Queries the current "Software used" values for earlier report years (the field was backfilled), output confidential
- 08_software_anon.R: Writes `data/anon/software.anon.{RDS,csv}`, the software used in replication packages (JIRA "Software used" checkboxes and "Software used (other)" free text, normalized), one row per manuscript, without any identifier, journal or date, so that it cannot be linked to `jira.anon.RDS` (software is not part of that file, to avoid re-identification of deposits)
- 10_jira_anon_publish.R: Does final cleaning and matching and writes out the anonymized file
- 99_push_box.R: Uploads extracted data to secure Box folder
- 99_render_README.R: Renders Rmd README file

## Instructions to Replicators
- Clone this repository onto your device or a GitHub Codespace

### Set up Docker
- The `Dockerfile` is used to build the Docker image.
- The image is built with the `build.sh` script, which requires a `TAG` argument, and will otherwise read parameters from the [`.myconfig.sh`](.myconfig.sh) file.

```bash
bash ./build.sh TAG
```
> [NOTE]: If working on BioHPC, remember to replace docker with docker1 in the relevant code.

- Use `ls-tags.sh` to list available tags.

```bash
bash ./ls-tags.sh
```

- To run the image as a Rstudio interactive development image, use

```bash
bash ./start_rstudio.sh TAG
```


- It defaults to the 2026-11-25 image if you don't specify a tag.

### Set up JIRA
- Obtain the per-individual API Key
- The API Key is not stored in this repository.
- Go to [https://id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)

![JIRA API token](images/jira-account-apitokens.png)

- Click on "Create API token"
- Enter a label for the token (e.g. "JIRA Extract")
- Copy the token to the clipboard

![JIRA API token](images/jira-account-api-copy.png)

- Use it with the Python scripts in this repository, in one of the following ways:
    - Set the environment variable `JIRA_API_KEY` to the token value
      - On github codespaces this involves creating a Github secret with the exact name `JIRA_API_KEY` and value of the key you get from JIRA
    - Create a file named `.env` in the root directory of this project, and add the following line to it:
      `JIRA_API_KEY=<token value>`
    - Pass the token value to the Python scripts when prompted

### Set up Box
- Location: [https://cornell.app.box.com/folder/143352802492](https://cornell.app.box.com/folder/143352802492)🔒
- We use the subfolder [`jira_exports`](https://cornell.app.box.com/folder/235801403908)🔒
- In order to up- and download, you need not just an API key, but a JSON file with other credentials. This file is called `client_enterprise_id,"_",client_key_id,"_config.json"`, e.g. `81483_bkgnsg4p_config.json`
  - The `client_enterprise_id` is identified in the JSON file itself as well
  - The `client_key_id` is the name of the key in the [Box developer console](https://cornell.app.box.com/developers/console/app/1590771/configuration)🔒
- The JSON file is key
  - It is not stored in this repository, but is stored in the Box folder `InternalData`
  - To use this, the file must be downloaded and stored in the root of the project directory
- Then the `.env` file needs to be appropriately adjusted with the relevant numbers as per below entered:

```dotenv
BOX_FOLDER_ID=12345678890
BOX_PRIVATE_KEY_ID=abcdef4g
BOX_ENTERPRISE_ID=123456
```

- Here:
  - The BOX_FOLDER_ID is the 12 digit number in the URL of the box folder `.../folder/12345678890?...` 
  - The BOX_PRIVATE_KEY_ID refers to the `publicKeyID` in the JSON file
  - The BOX_ENTERPRISE_ID is the number at the beginning of the name of the JSON file
- Alternatively, on Github Codespaces, these need to be encoded as secrets.

### Start Docker and Set up Environment

- Run `./start_rstudio.sh` (bash ./start_rstudio.sh from the command line) it should pull the image from the docker and open a port for you to develop in a familiar RStudio environment
  - On GitHub Codespaces you can access this port by clicking on ports and then the little globe icon to open it in a new tab
  - On a local computer, you may need to open a browser at <http://localhost:8787>
  - To obtain a console in the running Docker container, open a second terminal and connect: `
  
```bash
container_id=$(docker container ls | head -2 | tail -1 | awk ' { print $1 } ')
docker exec -it -u rstudio $container_id /bin/bash`
```

> [NOTE]: The remainder of the instructions assume you are working within the Docker environment. Adjust as necessary if you are only using the code base in your own environment.

- Change to the correct working directory:
  - Rstudio: click on `processing-jira-process-data/processing-jira-process-data.Rproj`
  - Console: cd to the correct directory
- Install any missing Python packages by running `pip install -r requirements.txt`.
- Set up **environment variables**:
  - Ensure an `.env` file is present in the root project directory (or your GitHub Secrets are set)
  - Ensure that the Box `JSON` file as outlined above is present in the root project directory
  - Provide JIRA and BOX information
  
> Template file

```
JIRA_USERNAME=
JIRA_API_KEY=
BOX_FOLDER_ID=
BOX_PRIVATE_KEY_ID=
BOX_ENTERPRISE_ID=
```

- Define start and end dates:
  - Update the `extractday`, `firstday`, and `lastday` fields in the [`programs/config.R`](programs/config.R) file.
  - You will need to manually provide them to the Python programs (for now)

### Obtain Extract

- `cd programs`
- To obtain extract **run `python3 01_download_issues.py -s ` 2025-12-01 ` -e ` 2026-11-30** with the relevant dates.
  - This will get the fields as specified in `data/metadata/jira-fields.xlsx`.
  - If fields need to be updated (they are keyed on names), edit `programs/00_jira_fields.py` to obtain the full list of fields, open the resulting Excel file (`data/metadata/jira-fields.xlsx`) and  mark the to-be-included fields with "True"
  - Otherwise running `programs/00_jira_fields.py` is not required.

- **Run R programs in numerical order** to create the confidential and anonymized files used for the report.
  - Running with `R CMD BATCH name_of_file.R` will create the necessary log files.
  - This is encapsulated in the `main.sh` file, for convenience:

```bash
cd programs
bash -x ./main.sh
```

- Push the extracted confidential data to Box, using the following code, which we specifically run manually:


``` bash
cd programs
R CMD BATCH 99_push_box.R
```

- Finally, run `99_render_README.Rout` to update the .Rmd README file and output a .md file and .html file.
  - Manually print the .html file to obtain a PDF.

## Citation
> Vilhuber, Lars. 2026. "Process data for the AEA Pre-publication Verification Service." *American Economic Association [publisher]*. Ann Arbor, MI: Inter-university Consortium for Political and Social Research [distributor], 2026-12-09. [https://doi.org/10.3886/E117876V8](https://doi.org/10.3886/E117876V8)

```
@techreport{10.3886/e117876V8,
  doi = {10.3886/E117876V8},
  url = {https://doi.org/10.3886/E117876V8},
  author = {Vilhuber,  Lars},
  title = {Process data for the AEA Pre-publication Verification Service},
  institution = {American Economic Association [publisher]},
  series = {ICPSR - Interuniversity Consortium for Political and Social Research},
  year = {2026}}
```

## References
Vilhuber, Lars. r YEAR. "Process Data for the AEA Pre-publication Verification Service." American Economic Association [publisher]. Ann Arbor, MI: Inter-university Consortium for Political and Social Research [distributor], r Sys.Date(). [r ICPSR_DOI](r ICPSR_DOI).

## Acknowledgements
This README was adapted from the social-science-data-editors/template_README template.

---
