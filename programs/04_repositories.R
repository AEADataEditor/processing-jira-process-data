# Export primary Repository usage
# Lars Vilhuber
# 2025-12-07

## Inputs: jira.conf.plus.RDS
## Outputs: file.path(basepath,"data","repository-usage.csv")

source(here::here("programs","config.R"),echo=TRUE)
if ( file.exists(here::here("programs","confidential-config.R"))) {
  source(here::here("programs","confidential-config.R"))
  # if not sourced, randomness will ensue
}
source(here::here("global-libraries.R"),echo=TRUE)


if (! file.exists(jira.conf.plus.rds)) {
  process_raw = FALSE
  error("Input file with confidential information not found - exiting")
}

repo.conf.plus <- readRDS(jira.conf.plus.rds) %>%
  filter(Status == "Done" & RepositoryDOI != "") %>%
  select(RepositoryDOI,ticket,Status,As.Of.Date)
  
repo.distinct <- repo.conf.plus %>%
  # keep the latest by As.Of.Date
  arrange(ticket, desc(As.Of.Date)) %>%
  group_by(ticket) %>%
  slice_head(n = 1) %>%
  ungroup() %>%
  distinct(RepositoryDOI,ticket)

# Check if there are duplicates for same ticket - should not be
dups <- repo.distinct %>%
  group_by(ticket) %>%
  filter(n()>1)

if ( nrow(dups) > 0 ) {
  error("There are multiple tickets entries for the same ticket. Will keep latest.")
}

# drop the ticket number

repo.distinct.anon <- repo.distinct %>%
  distinct(RepositoryDOI)

# While this is only the public Repository DOI, it is still
# for some as-of-yet unpublished cases, since we have not filtered for history here. For now, we keep this private.

# parse the repository DOIs
repo.use <- repo.distinct.anon %>%
  # strip out the doi.org part, keep the prefix
  mutate(DOI = str_remove(RepositoryDOI,"^https://doi.org/")) %>%
  separate(DOI, into=c("doi_prefix","doi_suffix"), sep="/", extra="merge") 

repo.use.table <- repo.use %>%
  group_by(doi_prefix) %>%
  mutate(usage_count = n()) 

# List DOIs for those not at openICPSR
repo.use.table %>% 
  filter(doi_prefix != "10.3886")

# Save the summary table
repo.use.releasable <- repo.use %>%
  group_by(doi_prefix) %>%
  summarize(usage_count = n()) 

saveRDS(repo.use.releasable,file=file.path(jiraanon,"repository-usage.Rds"))
write.csv(repo.use.releasable, file = file.path(basepath,"data","repository-usage.csv"), 
            row.names = FALSE)

# ---- Primary deposit per manuscript (current report year) -----------------------------------
# Unit: manuscripts as in the report (Tasks with an MC number, AEA journals including P&P, no
# Update/Contact-only tickets, grouped by mc_number); the deposit is read from the MOST RECENT
# ticket of the manuscript (a manuscript can move from openICPSR to another repository).
#   openICPSR          openICPSR Project Number currently set (or a 10.3886 RepositoryDOI)
#   World Bank         RepositoryDOI prefix 10.60572 (Reproducible Research Repository), or no DOI
#                      yet and the external party is the World Bank (deposit made by the World Bank)
#   Zenodo             10.5281;  Harvard Dataverse  10.7910;  Other  any other DOI prefix
#   Not recorded       none of the above
# Public output: counts only (no identifiers). Confidential: list of non-openICPSR manuscripts.
lne <- function(v) { v <- as.character(v); v <- v[!is.na(v) & v != ""]; if (length(v)) v[length(v)] else "" }
# current value (last state): a number or DOI that was cleared counts as empty, as in the JIRA filter
cur <- function(v) { v <- as.character(v[length(v)]); if (is.na(v)) "" else v }
dep <- readRDS(jira.conf.plus.rds) %>%
  filter(!is.na(mc_number), mc_number != "") %>%
  mutate(orig_order = row_number()) %>%                 # extract lists the most recent state first;
  arrange(ticket, As.Of.Date, desc(orig_order)) %>%     # it breaks ties in As.Of.Date
  group_by(ticket) %>%
  summarize(mc_number = last(mc_number), date_created = first(date_created),
            Journal = lne(Journal), MCStatus = lne(MCStatus), Status = lne(Status),
            icpsr = cur(openICPSR.Project.Number), doi = cur(RepositoryDOI),
            party = lne(External.party.name), .groups = "drop") %>%
  filter(!(Journal %in% c("non-AEA journal", "World Bank")),
         !grepl("Update|Contact only", MCStatus)) %>%
  arrange(mc_number, date_created) %>%
  group_by(mc_number) %>%
  summarize(last_ticket = last(ticket), Journal = last(Journal), Status = last(Status),
            icpsr = last(icpsr), doi = last(doi), party = last(party), .groups = "drop") %>%
  mutate(prefix = sub("/.*", "", sub("^https?://(dx\\.)?doi\\.org/", "", doi)),
         repository = case_when(icpsr != "" | prefix == "10.3886"           ~ "openICPSR",
                                prefix == "10.60572"                         ~ "World Bank",
                                doi == "" & grepl("world.?bank", party, ignore.case = TRUE) ~ "World Bank",
                                prefix == "10.5281"                          ~ "Zenodo",
                                prefix == "10.7910"                          ~ "Harvard Dataverse",
                                doi != ""                                    ~ "Other",
                                TRUE                                         ~ "Not recorded"))
write.csv(dep %>% filter(repository != "openICPSR") %>%
            select(last_ticket, Journal, Status, repository, doi) %>% arrange(repository, last_ticket),
          file.path(jiraconf, "deposits_non_openicpsr.csv"), row.names = FALSE)
deposits.anon <- dep %>%
  mutate(report_year = as.integer(substr(lastday, 1, 4)),
         repository = factor(repository, levels = c("openICPSR", "World Bank", "Zenodo",
                                                    "Harvard Dataverse", "Other", "Not recorded"))) %>%
  count(report_year, repository, name = "manuscripts", .drop = FALSE) %>%
  mutate(repository = as.character(repository))
print(deposits.anon)
saveRDS(deposits.anon, deposits.anon.rds)
write.csv(deposits.anon, deposits.anon.csv, row.names = FALSE)
message("sha256 (R object): ", digest::digest(readRDS(deposits.anon.rds), algo = "sha256"))
