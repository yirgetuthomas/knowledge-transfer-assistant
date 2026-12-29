# Limitations of PnP Modern Search

These limitations were found while evaluating PnP Modern Search (version 4.8) as the search experience for a SharePoint Online site.

PnP Modern Search is built on a set of predefined templates and configurations, which may not always meet an organization's specific needs. Its customization options are limited: changing the search experience beyond the provided templates may need extra development.

## Limitations found

- **No dropdown search:** there is a search box to search results, but no dropdown option.
- **No dynamic filtering by content type:** there is no option to filter results dynamically by the custom content types available in a specific site collection.
- **No custom UI:** the web part's UI can only come from its templates; there is no way to give it a fully custom UI.
- **Limited refining:** there is no option to refine search results by any field value of a given document library.
- **No download:** there is no option to add a download function to the results.
- **No clear:** there is no option to add a clear (reset) function.

## Conclusion

PnP Modern Search is a flexible and easy-to-use way to customize search in SharePoint, but it may not suit every organization, especially those with complex search requirements or those that need full control over the search experience. In those cases, a custom SharePoint Framework (SPFx) search web part is the alternative.
