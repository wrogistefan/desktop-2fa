# MSIX Store submission automation

Microsoft provides an MSIX submission REST API, the Microsoft Store Developer CLI
(`msstore`) and the Microsoft StoreBroker PowerShell module. Use the MSIX path,
not the separate MSI/EXE submission API.

## First release and authentication

Complete the first app submission, including the age-rating questionnaire, in
Partner Center. The CLI requires the first publication to be complete before
automating updates. The owner selected public visibility with a manual publishing
hold, as described in [the submission handoff](store-submission.md).

Associate an Entra tenant/application with the developer account. Its Tenant ID,
Client ID and credential are separate from the MSIX Publisher, PFN and Store ID.
Store credentials only in an appropriate secret store, never in the repository,
chat, generated reports or logs. No Store API credential is configured here.
See [API prerequisites](https://learn.microsoft.com/en-us/windows/uwp/monetize/create-and-manage-submissions-using-windows-store-services).

## Subsequent updates

The API can create/update submissions and listings, upload packages/screenshots,
commit submissions and query their status. The upload uses a temporary SAS URL;
treat that URL as a credential. Do not mix panel edits into an API-created draft.
See [submission operations](https://learn.microsoft.com/en-us/windows/uwp/monetize/manage-app-submissions).

The official CLI supports free-product MSIX updates and CI integration. That
matches the owner's Free selection. Recommended next integration: a manual
workflow using an approved immutable package, localized assets and a protected
environment. Keep preparation/status checks separate from the action that submits
for certification. Preserve private-audience/hold settings; never publish on
every push. No such workflow or account operation is enabled by this document.
See [MSIX Developer CLI](https://learn.microsoft.com/en-us/windows/apps/publish/msstore-dev-cli/overview).

Partner Center still handles certification decisions and account/age-rating
setup. API support does not bypass the open redistribution gate #169 or authorize
public release. Pricing Version 2 has API limitations; check the actual product
configuration before changing price/availability through automation.
