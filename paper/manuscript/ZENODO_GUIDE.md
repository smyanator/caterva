# Minting the Zenodo DOI

Written 2026-12-31. Closes checklist item 1.3 in `SUBMISSION_GUIDE.md`, which is
the only blocking item you can finish alone, today, without anybody's help.

Budget twenty minutes, plus ten if you rehearse on the sandbox first.

## Read this part before you click anything

**A published Zenodo record is permanent.** You cannot delete it. You can edit
its metadata afterwards and you can add new versions, but the DOI and the files
stay, and removing a record takes a support request with a reason. So the two
mistakes worth avoiding are archiving the wrong repository and archiving before
the paper's own text is final.

Zenodo's sandbox exists for exactly this. `https://sandbox.zenodo.org` works the
same way, mints throwaway DOIs, and nothing there is permanent. If this is your
first Zenodo record, do the whole thing there once. The ten minutes buys you the
right to make your mistake somewhere it does not count.

## Which repository gets the DOI

**`caterva`.** Archive the repository you already have, today.

This reverses what this guide said on its first draft, and the reversal is the
point. I had suggested mirroring the project into a second repository named after
the finding rather than the program, and `main.tex` cited that mirror as the
paper's artifact. With the mirror not yet populated, that citation made a DOI
impossible to mint without first doing a migration — so the Availability
statement now points back at `caterva`, and the mirror is no longer on the
critical path.

It is also the better answer on its own merits, which I underweighted. A mirror
is a liability for a cited artifact: two repositories holding the same content
diverge the moment either takes a commit, and the one carrying the DOI is then
quietly not the one being developed. `caterva` has the history, the CI and the
issues. The snapshot a DOI resolves to is frozen regardless of what the
repository is called, so the name buys presentation and costs correctness.

If you still want the paper-named repository, make it after the DOI exists and
treat it as a redirect, not as the citation.

**`caterva` is already public**, so there is nothing to change before minting.

## The metadata is already written

`.zenodo.json` is committed at the repository root, and Zenodo reads it instead
of guessing. Without it Zenodo would have taken `CITATION.cff`, which describes
Caterva the software — the wrong thing for an archive the paper cites as its
data and analysis.

It declares the title, Apache-2.0, you as sole creator with your school as
affiliation, the manuscript's seven keywords plus `reproducibility`, and a
description that states three things a reader following the DOI needs before
they reuse anything:

- the labels are AI annotations that no human biochemist has adjudicated,
- the error rates are therefore lower bounds,
- the licensing is not uniform — code Apache-2.0, BRENDA data CC BY 4.0, and no
  SABIO-RK record redistributed at all, since their terms forbid it.

`Tests/test_zenodo_metadata.py` holds that honest. It fails if an ORCID appears
while you have none, if the keywords drift from the manuscript's, if the
description drops the unadjudicated caveat while checklist item 1.1 is still
open, or if the record cites a Zenodo DOI that does not exist yet. All four were
mutation-tested.

**It must be committed at the tagged commit.** Zenodo reads the file from the
tarball of the release, not from the branch head. A `.zenodo.json` added after
tagging is not read.

## Steps

1. Go to `https://zenodo.org` and **Log in with GitHub**. Use GitHub rather than
   an email account: the repository integration only sees repositories of the
   GitHub identity you logged in with.
2. Authorise Zenodo when GitHub asks. It needs `admin:repo_hook` to install the
   release webhook — that is what the permission screen is for, and it is the
   whole mechanism.
3. Open `https://zenodo.org/account/settings/github/`. Your repositories are
   listed; hit **Sync** if the new one is missing, since the list caches.
4. **Flip the toggle ON for `caterva`.**
5. **Only now** create the release. Toggling after a release does not archive
   that release — Zenodo starts listening at the moment you flip the switch, and
   a release made before it is invisible. If you have already tagged, cut a new
   release with a new tag; do not expect a re-sync to pick up the old one.

   On GitHub: Releases → Draft a new release → new tag. The repository already
   has 33 tags up to `v0.7.1`, which version the software. This release is the
   paper's archive, so give it a tag that says so rather than continuing that
   series — `paper-v1` reads unambiguously in a reference list, and leaves the
   `v0.7.x` line free to go on meaning the program.

   Title it for the paper, not the program -- the repository is named for the
   program, so the release title is where a reader learns this snapshot is the
   paper's archive. Point the release notes at the manuscript and say the labels
   are unadjudicated.
6. Publish the release. Zenodo picks it up in a minute or two; the badge and DOI
   appear on the same settings page. The archive is about 74 MB, which is well
   inside Zenodo's 50 GB limit, so it will not be refused for size.

## Two DOIs, and which one goes in the paper

Zenodo mints two:

- a **concept DOI**, which always resolves to the newest version, and
- a **version DOI**, which resolves to this snapshot for ever.

**Cite the version DOI in Availability.** The point of the citation is that a
referee reads the same bytes you did; a concept DOI silently moves if you ever
release again, which defeats it. Mention the concept DOI alongside it so readers
can find later versions. Zenodo's own citation box shows the concept DOI by
default, so take the version one deliberately.

## After the DOI exists

1. Replace the "No archived snapshot with a DOI exists yet. One is needed before
   publication." sentence in `main.tex` with the version DOI, and keep the
   repository URLs — a DOI and a URL answer different questions.
2. Add `doi:` to `CITATION.cff` and the Zenodo badge to `README.md`.
3. Add it to `.zenodo.json` as a `related_identifiers` entry **only** if it is
   the DOI of a *different* record, such as the published paper. The test
   forbids the record citing its own DOI, because that identifier does not exist
   until the moment it is minted.
4. Rebuild: `latexmk -pdf` in `paper/manuscript/`, then
   `python paper/manuscript/make_numbers.py --check`.
5. Tick item 1.3 in `SUBMISSION_GUIDE.md`.

## What this does and does not unblock

It closes 1.3 and gives the paper a citable, permanent artifact — a real
improvement over a bare GitHub URL, which a referee can reasonably object to
because the contents can change after review.

It does **not** make the paper submittable. Item 1.1, expert adjudication, is
still open, and `main.tex` still says in Methods that by its own pre-registered
protocol the manuscript is not ready for submission until that is done. The DOI
does not touch that sentence, and minting it is not progress toward it.

The honest reason to do it today is that it is twenty minutes of work that can
be done while the curator emails sit unanswered, and that the archive is a thing
other people can run their own resolvers against whether or not this paper is
ever accepted.
