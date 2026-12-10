# Sanity checks on the raw JIRA extract, before anonymization.
#
# Input:  data/confidential/issue_history_(extractday).csv
# Output: data/confidential/sanity/*.csv  (CONFIDENTIAL: manuscript numbers, ticket keys)
#         printed counts only (no identifiers) in the .Rout file
#
# 1. Full list of manuscripts processed in the reference period (one row per manuscript).
# 2. Tickets/manuscripts with missing fields that are required for specific tables of
#    the annual report (see report-aea-data-editor-YYYY/programs):
#      Journal                      -> Tables "journal numbers", "rounds" (12_, 13_)
#      Manuscript Central identifier-> every manuscript-level count
#      MCRecommendation(V2)/MCStatus-> Table "response options" (11_)
#      DCAF_Access_Restrictions_V2  -> Table "access provision" (06_, 16_)
#      Update type                  -> Table "updates" (15_)
#      External party name          -> Table "externals", third-party appendix (15_)
#      Assignee                     -> list of replicators (02_)
# 3. Technical checks: changelog truncation (JIRA returns at most 100 history
#    entries per issue), tickets created on lastday, duplicated MC numbers across journals.

source(here::here("programs","config.R"),echo=TRUE)
source(here::here("global-libraries.R"),echo=TRUE)
options(tidylog.display = list())   # quiet

exportfile <- file.path(jiraconf,paste0(issue_history.prefix,extractday,".csv"))
sanity     <- file.path(jiraconf,"sanity")
dir.create(sanity,showWarnings = FALSE)

raw <- read.csv(exportfile, stringsAsFactors = FALSE, check.names = TRUE) %>%
  rename(ticket = Key) %>%
  mutate(row_in_file = row_number(),
         date_created = as.Date(substr(Created,1,10)),
         date_asof    = as.Date(substr(As.Of.Date,1,10)))

# Clean the "[<JIRA CustomFieldOption: value='X', id='..'>]" representation
clean_opt <- function(x) {
  x <- ifelse(is.na(x),"",x)
  has <- grepl("value='",x,fixed=TRUE)
  x[has] <- sapply(regmatches(x[has],gregexpr("value='[^']*'",x[has])),
                   function(v) paste(sub("value='([^']*)'","\\1",v),collapse=";"))
  trimws(x)
}

# Tickets flagged "Exclude from report" = Yes (current value) are dropped, as in 02_.
if ("Exclude.from.report" %in% names(raw)) {
  excl <- raw %>% group_by(ticket) %>% slice(1) %>% ungroup() %>%
    filter(grepl("Yes", Exclude.from.report)) %>% pull(ticket)
  message("Excluded from report: ", length(excl))
  raw <- raw %>% filter(!(ticket %in% excl))
}

# Rows per ticket: the first row of each ticket is the CURRENT state.
nrows <- raw %>% count(ticket, name = "history_rows")

latest <- raw %>%
  group_by(ticket) %>% filter(row_in_file == min(row_in_file)) %>% ungroup() %>%
  left_join(nrows, by = "ticket") %>%
  mutate(across(c(Agreement.signed, Update.type, MCStatus, MCRecommendation, MCRecommendationV2,
                  External.validation, DCAF_Access_Restrictions_V2, Journal, Non.compliant),
                clean_opt),
         mc_number = sub("\\..*","",Manuscript.Central.identifier))

# ever reached "Submitted to MC" (the definition of a completed assessment in 03_jira_dataprep.R)
submitted <- raw %>% filter(Status == "Submitted to MC") %>% distinct(ticket) %>% pull(ticket)

tasks <- latest %>%
  filter(Issue.Type == "Task",
         date_created >= as.Date(firstday), date_created <= as.Date(lastday)) %>%
  mutate(ever_submitted = ticket %in% submitted)

# ---- 1. Full list of manuscripts ---------------------------------------------
manuscripts <- tasks %>%
  filter(mc_number != "") %>%
  arrange(mc_number, desc(date_created)) %>%
  group_by(mc_number) %>%
  summarize(journal         = paste(sort(unique(Journal[Journal != ""])), collapse = ";"),
            n_tickets       = n(),
            n_submitted     = sum(ever_submitted),
            tickets         = paste(ticket, collapse = ";"),
            first_created   = min(date_created),
            latest_ticket   = first(ticket),
            latest_status   = first(Status),
            latest_mcstatus = first(MCStatus),
            latest_reco     = first(paste0(MCRecommendationV2, MCRecommendation)),
            access_v2       = first(DCAF_Access_Restrictions_V2),
            .groups = "drop")
write.csv(manuscripts, file.path(sanity,"manuscripts_processed.csv"), row.names = FALSE)

# ---- 2. Missing fields ---------------------------------------------------------
checks <- list(
  no_mc_number       = tasks %>% filter(mc_number == "", !grepl("Update|Contact only", MCStatus)),
  no_journal         = tasks %>% filter(Journal == "", !grepl("Update|Contact only", MCStatus)),
  submitted_no_reco  = tasks %>% filter(ever_submitted, MCStatus == "" ,
                                        MCRecommendation == "", MCRecommendationV2 == ""),
  submitted_no_mcstatus = tasks %>% filter(ever_submitted, MCStatus == ""),
  update_no_type     = tasks %>% filter(grepl("Update", MCStatus), Update.type == ""),
  external_no_party  = tasks %>% filter(External.validation == "Yes", External.party.name == ""),
  submitted_no_assignee = tasks %>% filter(ever_submitted, Assignee == ""),
  noncompliant_open  = latest %>% filter(Non.compliant == "Yes", !(Status %in% c("Done"))),
  noncompliant_done  = latest %>% filter(Non.compliant == "Yes", Status %in% c("Done")),
  changelog_truncated= tasks %>% filter(history_rows >= 101),
  created_on_lastday = tasks %>% filter(date_created == as.Date(lastday))
)
# access: manuscript level, as in the report's 06_prepare_access_categories.R:
# AEA journals, MCStatus contains "CA", no ticket of the manuscript has access information
checks$manuscript_no_access <- tasks %>%
  filter(grepl("CA", MCStatus), Journal != "non-AEA journal", mc_number != "") %>%
  arrange(mc_number, desc(date_created)) %>%
  group_by(mc_number) %>% filter(all(DCAF_Access_Restrictions_V2 == "")) %>% slice(1) %>% ungroup()
# same MC number in several journals
checks$mc_multiple_journals <- manuscripts %>% filter(grepl(";", journal))

keep <- c("ticket","mc_number","Journal","Status","MCStatus","MCRecommendation","MCRecommendationV2",
          "Update.type","External.validation","DCAF_Access_Restrictions_V2","Non.compliant",
          "date_created","history_rows","journal","tickets","latest_status")
summary <- data.frame()
for (n in names(checks)) {
  d <- checks[[n]]
  write.csv(d[, intersect(keep, names(d))], file.path(sanity, paste0("check_", n, ".csv")), row.names = FALSE)
  summary <- rbind(summary, data.frame(check = n, n = nrow(d)))
}

# Journal distribution (aggregate, no identifiers)
journals <- tasks %>% count(Journal, ever_submitted)

message("===== SANITY CHECKS (", extractday, "; period ", firstday, " to ", lastday, ") =====")
message("Tasks in period: ", nrow(tasks), "; ever submitted: ", sum(tasks$ever_submitted),
        "; manuscripts: ", nrow(manuscripts))
print(summary)
print(journals)
write.csv(summary, file.path(sanity,"summary.csv"), row.names = FALSE)
