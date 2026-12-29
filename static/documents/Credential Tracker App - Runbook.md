# Credential Tracker App: Runbook

## What the app does

The Credential Tracker App lets employees record their professional credentials: certifications, licenses and degrees. Each employee can add, view, edit and delete their own records. Admins can manage the list of credential types, see every employee's records, export them to Excel and compare results between quarters on a report screen.

The solution has three layers:

| Layer | Built with | What it holds |
| --- | --- | --- |
| Back end | SharePoint lists | The credential records, the credential types and the list of admins |
| Middle tier | Power Automate flows | Looking up employee IDs, exporting to Excel, tracking active users and sending reminders |
| Front end | Power Apps canvas app | The screens employees and admins use |

## Back end: SharePoint lists

### Credentials list
The main list. Every certification, license or degree an employee submits from the app is saved here as one item.

- Users need **Edit** permission on this list, or the app fails when they save a record.
- The list has an **Active User** column (Yes/No). A flow keeps it up to date (see *Sync Active Users* below). The app uses it to hide records of people who have left the department.
- Each record has a **Status**, such as *In Progress*. The yearly reminder flow uses it.

### Credential Types list
Stores every credential type (certifications, licenses, degrees) that employees can choose. The app reads this list to fill the credential-type dropdown on the Add and Edit screens. Admins maintain it from the Manage Credential Types screen, so new types don't need a change to the app.

### Credential Tracker Admins list
Controls who sees the admin features. A person listed here sees the three admin screens (Manage Credential Types, All Credentials and Reports) and has full control on them. Anyone not on this list sees only the employee screens.

To make someone an admin, add them to this list. No change to the app is needed.

## Middle tier: Power Automate flows

Each flow name ends with the environment it runs in, for example `_Production`, so the Dev, Test and Production copies can't be confused.

### Get Employee ID (instant flow)
- **Trigger:** called from the app (a button, or instant, flow).
- **What it does:** looks up the current user's employee ID in the corporate directory and returns it to the app.
- **Where it shows:** the Add Credential, Details and Edit screens show the user's employee ID.

### Export Credentials to Excel (instant flow)
- **Trigger:** an admin clicks **Export** on the All Credentials screen.
- **What it does:** writes the records shown on that screen to an Excel file and emails it as an attachment to the admin who clicked Export.

### Sync Active Users (automated flow)
- **Trigger:** a user is removed from the department's all-users security group in Microsoft Entra ID (Azure AD).
- **What it does:** if that user has records in the Credentials list, it sets **Active User** to *No* on them. Records of current group members stay *Yes*.
- **Why:** the All Credentials screen shows only active users, so admins don't see records of people who have left.
- **Setup note:** the flow watches one security group. When you deploy the app to a new environment, point the flow at that environment's group by its object ID. Don't hard-code the ID in the flow; keep it in an environment variable.

### Annual Credential Reminder (scheduled flow)
- **Trigger:** runs once every 12 months.
- **What it does:** emails every user who still has a record with Status *In Progress*. The email links straight to the **My Credentials** screen, so the user can update the record.

## Front end: Power Apps canvas app

The home screen shows one button per screen. Which buttons appear depends on whether the user is on the Credential Tracker Admins list.

| Screen | Who sees it | What it does |
| --- | --- | --- |
| My Credentials | Everyone | Lists the user's own records; open one to view, edit or delete it |
| Add Credential | Everyone | Form for a new record; the credential-type dropdown comes from the Credential Types list |
| Manage Credential Types | Admins | Add, edit or remove credential types |
| All Credentials | Admins | Every active user's records, with an Export to Excel button |
| Reports | Admins | Compares the percentage change between quarters, by credential type and status |

Regular users therefore see two buttons on the home screen; admins see all five.

## Common issues

| Problem | Likely cause | Fix |
| --- | --- | --- |
| A user can't save a new record | They don't have Edit permission on the Credentials list | Grant Edit on the list (through the site's members group) |
| Someone who should be an admin sees only two buttons | They aren't on the Credential Tracker Admins list | Add them to the list, then have them reopen the app |
| A former employee's records still show on All Credentials | Sync Active Users didn't run, or watches the wrong group | Check the flow's run history and the group ID in its environment variable |
| The employee ID is blank on the form | Get Employee ID failed, or the user has no employee ID in the directory | Check the flow's run history and the user's directory profile |
| An admin didn't receive the Excel export | Export Credentials to Excel failed or the email went to junk | Check the flow's run history; check the admin's junk folder |
