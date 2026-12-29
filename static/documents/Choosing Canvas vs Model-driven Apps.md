# Choosing Canvas vs Model-driven Apps

This guide compares the two kinds of Power Apps and walks through one real design decision: why a canvas app was chosen for a record-tracking app built on SharePoint lists.

## Canvas apps

You build a canvas app by dragging controls onto screens, so you decide exactly how every screen looks and behaves. A canvas app can connect to many data sources, such as SharePoint, Excel, Dataverse and Dynamics 365, and you add logic with Power Fx formulas.

Canvas apps suit:
- apps that need a custom, branded user interface
- dashboards and data-visualization tools
- prototypes and proofs of concept you need to build quickly

**Example:** an app to track a team's project progress. A canvas app can show a custom dashboard with project status, completed tasks and upcoming deadlines, use charts to visualize the data, and calculate metrics such as percent complete or the estimated finish date.

## Model-driven apps

Model-driven apps are built on **Dataverse** (formerly Common Data Service). You define the data model and business logic first, and the app generates the user interface from them.

- **The data model** defines the structure of the data: tables, columns and the relationships between tables.
- **The business logic** defines the rules and processes: business rules, workflows and custom actions.

Model-driven apps take a more structured approach than canvas apps. They suit apps with many related tables and heavy data integration, such as CRM or HR systems.

**Example:** an app to manage HR processes. You define tables for employees, positions, departments and benefits, link them (each employee belongs to a department and holds a position), and add business logic such as onboarding and offboarding workflows, or rules that calculate benefits from position and tenure.

## Summary of the difference

| | Canvas app | Model-driven app |
| --- | --- | --- |
| You start from | The screens | The data model |
| Control over the UI | Full: you place every control | Limited: the UI is generated from the data model |
| Data sources | Many, including SharePoint lists | Dataverse |
| Best for | Custom UI, simple data, fast builds | Complex data with many related tables |
| Skill needed | Lower: drag and drop plus Power Fx | Higher: data modelling in Dataverse |

## Decision: a record-tracking app on SharePoint lists

### The requirements
- Records are stored in **SharePoint lists**.
- Users add, view and edit records.
- The record's creator and their manager are **notified when its status changes**, and an email goes out when a record is **published**.
- Records can be **exported to Word or PDF**.
- The data model is simple: **one main table** of records.

### Why a canvas app was chosen
- **User interface:** the app needs screens that show SharePoint list data and let users add, view and edit records. A canvas app builds this directly with standard forms and galleries.
- **Data source:** the data lives in SharePoint lists. Canvas apps connect to SharePoint natively, while model-driven apps need the data in Dataverse.
- **Simple workflows:** the notifications (status changes, publishing) are simple. Power Automate flows triggered from the SharePoint list handle them, so no model-driven business process is needed.
- **Export:** a canvas app can create a PDF of a screen with the `PDF()` function. For Word, the app calls a Power Automate flow that fills a Word template ("Populate a Microsoft Word template") and can convert it to PDF.
- **Data model:** one main table doesn't need the relationship modelling that model-driven apps are built for.
- **Ease of development:** a canvas app can be built faster, with drag-and-drop controls and templates. A model-driven app needs more advanced skills and takes longer.
- **Offline use:** canvas apps can be designed to work offline, which helps users with poor or no connection.

### Conclusion
A canvas app is the better fit: it gives a custom user interface over SharePoint lists, uses Power Automate for the simple notifications, supports exporting records, and is quicker to build than a model-driven app.
