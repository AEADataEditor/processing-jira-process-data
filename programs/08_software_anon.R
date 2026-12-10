# Software used in replication packages: anonymous file, not linked to deposits
# 2026-12
#
# The JIRA field "Software used" (multi-checkbox, customfield_10553, introduced 2026 and backfilled
# for earlier years) and the free-text "Software used (other)" (customfield_10554) are NOT part of
# jira.anon.RDS: combined with process data, software combinations could re-identify deposits.
# This program writes a separate file with one row per manuscript and NO identifier, journal or
# date: only the report year and the (normalized) software lists. Rows are sorted by content, so
# that row order carries no information either.
#
# Input:  software.conf.rds (confidential, 02_jira_anonymize.R), software.history.csv (07_software_history.py)
# Output: software.anon.rds / .csv (public)
#   report_year    year of the report (tickets created December 1 to November 30; current period from
#                  software.conf.rds, earlier years from 07_software_history.py)
#   software       checkbox values, ";"-separated, sorted ("" = not recorded)
#   software_other free-text values, normalized, ";"-separated, sorted; values that are also
#                  checkbox options are moved to `software`; placeholders (Unknown, N/A, ...) dropped

source(here::here("programs","config.R"),echo=TRUE)
source(here::here("global-libraries.R"),echo=TRUE)

sw.conf <- readRDS(software.conf.rds)

# Multi-checkbox values: current state is serialized as "[<JIRA CustomFieldOption: value='Stata', ...>]",
# earlier states (changelog) as "Stata,R". Free text: comma- or semicolon-separated.
split_values <- function(x) {
  x <- ifelse(is.na(x), "", as.character(x))
  lapply(x, function(v) {
    if (grepl("value='", v, fixed = TRUE)) {
      out <- sub("value='([^']*)'", "\\1", regmatches(v, gregexpr("value='[^']*'", v))[[1]])
    } else {
      out <- strsplit(v, "\\s*[,;]\\s*")[[1]]
    }
    out <- trimws(out)
    out[out != ""]
  })
}

# Normalization of free-text values (case-insensitive). Extend as new spellings appear.
other.map <- c("latex" = "LaTeX", "jupyter" = "Jupyter", "jupyternotebook" = "Jupyter",
               "jupyter notebook" = "Jupyter", "c/c++" = "C++", "c" = "C++", "c++" = "C++",
               "eviews" = "EViews", "gams" = "GAMS", "gauss" = "GAUSS", "netlogo" = "NetLogo",
               "originpro" = "OriginPro", "stattransfer" = "Stat/Transfer", "stat/transfer" = "Stat/Transfer",
               "wolframscript" = "Mathematica", "ztree" = "z-Tree", "z-tree" = "z-Tree",
               "sql" = "SQL", "bash" = "bash", "perl" = "Perl", "java" = "Java", "docker" = "Docker",
               "slurm" = "SLURM", "gcc" = "GCC", "mpicc" = "MPICC", "spss" = "SPSS", "gurobi" = "Gurobi",
               "knitro" = "Knitro", "mosek" = "Mosek", "chatgpt" = "ChatGPT",
               "texstudio" = "LaTeX", "lyx" = "LaTeX", "eview" = "EViews", "jupiter" = "Jupyter",
               "absoft_fortran" = "Fortran", "matlab_coder" = "MATLAB", "arcmap" = "ArcGIS", "gis" = "ArcGIS",
               "visual_studio" = "Visual Studio", "iris_toolbox" = "IRIS Toolbox", "mpicc" = "MPI", "openmp" = "OpenMP")
other.drop <- c("unknown", "bogus", "n/a", "na", "none", "-")

# Unit: manuscripts, as in the report (report repository, 03_jira_clean.R): assessment tickets only
# (post-publication Update and Contact-only tickets excluded, by their current MCStatus), AEA journals.
# Value per manuscript: current value of the most recently created ticket that has one.
# AEA P&P is excluded: software is not recorded for P&P papers (different verification process)
sw.exclude.journals <- "AEA P&P"
last_nonempty <- function(v) { v <- v[!is.na(v) & v != ""]; if (length(v)) v[length(v)] else "" }
sw <- sw.conf %>%
  mutate(orig_order = row_number()) %>%            # extract lists the most recent state first;
  arrange(ticket, As.Of.Date, desc(orig_order)) %>%  # it breaks ties in As.Of.Date
  group_by(ticket) %>%
  summarize(mc_number    = last(mc_number),
            date_created = first(date_created),
            Journal      = last_nonempty(Journal),
            MCStatus     = last_nonempty(MCStatus),
            Status       = last_nonempty(Status),
            sw.raw       = last_nonempty(Software.used),
            other.raw    = last_nonempty(Software.used.other), .groups = "drop") %>%
  filter(!(Journal %in% c("non-AEA journal", "World Bank", sw.exclude.journals)),
         !grepl("Update|Contact only", MCStatus)) %>%
  arrange(mc_number, date_created) %>%
  group_by(mc_number) %>%
  summarize(last_ticket = last(ticket),
            Status      = last(Status),
            Journal     = last(Journal),
            sw.raw      = last_nonempty(sw.raw),
            other.raw   = last_nonempty(other.raw), .groups = "drop") %>%
  mutate(report_year = as.integer(substr(lastday, 1, 4)))

# Earlier report years (07_software_history.py): current values only (the field was backfilled), one
# row per ticket. Same unit: Tasks with an MC number, AEA journals, no Update/Contact-only; manuscripts
# identified by the MC number without revision suffix (as in 02_jira_anonymize.R), per report year.
if (file.exists(software.history.csv)) {
  hist.sw <- read.csv(software.history.csv, stringsAsFactors = FALSE, colClasses = "character") %>%
    rename(mcid = Manuscript.Central.identifier) %>%
    mutate(mcid = if_else(substr(mcid, 1, 4) %in% c("aer.", "pol.", "app."),
                          sub(".", "-", mcid, fixed = TRUE), mcid),
           mc_number = sub("\\..*", "", mcid),
           report_year = as.integer(report_year)) %>%
    filter(mc_number != "", report_year < as.integer(substr(lastday, 1, 4)),
           !(Journal %in% c("non-AEA journal", "World Bank", sw.exclude.journals)),
           !grepl("Update|Contact only", MCStatus)) %>%
    arrange(report_year, mc_number, created) %>%
    group_by(report_year, mc_number) %>%
    summarize(sw.raw    = last_nonempty(Software.used),
              other.raw = last_nonempty(Software.used..other.), .groups = "drop")
  sw <- bind_rows(hist.sw, sw)
} else warning("No earlier years: ", software.history.csv, " not found (run 07_software_history.py)")

checkbox <- sw$sw.raw %>% split_values()
other    <- sw$other.raw %>% split_values()
options  <- sort(unique(unlist(checkbox)))
message("Checkbox options found: ", paste(options, collapse = ", "))

norm_other <- function(v) {
  k <- tolower(v)
  v <- ifelse(k %in% names(other.map), other.map[k], v)
  v[!(tolower(v) %in% other.drop)]
}
software.anon <- tibble(
  report_year = sw$report_year,
  pair = mapply(function(cb, ot) {
    ot <- norm_other(ot)
    to.cb <- ot[tolower(ot) %in% tolower(options)]            # free text that is a checkbox option
    cb <- c(cb, options[match(tolower(to.cb), tolower(options))])
    ot <- setdiff(ot, to.cb)
    c(paste(sort(unique(cb)), collapse = ";"), paste(sort(unique(ot)), collapse = ";"))
  }, checkbox, other, SIMPLIFY = FALSE)) %>%
  mutate(software       = vapply(pair, `[`, "", 1),
         software_other = vapply(pair, `[`, "", 2)) %>%
  select(-pair) %>%
  mutate(last_ticket = if ("last_ticket" %in% names(sw)) sw$last_ticket else NA_character_,
         Status = sw$Status, Journal = sw$Journal)

# Confidential: current-year manuscripts without software recorded (most recent ticket), for fixing in
# JIRA (06_jira_sanity_filters.py filter "Software not recorded")
not.rec <- software.anon %>%
  filter(report_year == as.integer(substr(lastday, 1, 4)), software == "", software_other == "") %>%
  select(last_ticket, Status, Journal) %>% arrange(last_ticket)
write.csv(not.rec, file.path(jiraconf, "software_not_recorded.csv"), row.names = FALSE)
message("Current year, software not recorded: ", nrow(not.rec), " (", file.path(jiraconf, "software_not_recorded.csv"), ")")

# public file: no identifiers, no journal, no status
software.anon <- software.anon %>% select(report_year, software, software_other) %>%
  arrange(report_year, software, software_other)

print(software.anon %>% group_by(report_year) %>%
        summarize(manuscripts = n(), recorded = sum(software != "" | software_other != "")))
message("Manuscripts: ", nrow(software.anon),
        "; software recorded: ", sum(software.anon$software != "" | software.anon$software_other != ""),
        "; with other software: ", sum(software.anon$software_other != ""))
print(software.anon %>% filter(software_other != "") %>%
        separate_rows(software_other, sep = ";") %>% count(software_other, sort = TRUE), n = 50)

saveRDS(software.anon, software.anon.rds)
write.csv(software.anon, software.anon.csv, row.names = FALSE)
message("sha256 (R object): ", digest::digest(readRDS(software.anon.rds), algo = "sha256"))
