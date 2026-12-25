<#-- M&E System Platform email layout: navy header, orange rule, white card (as the API's EmailTemplates). -->
<#macro emailLayout>
<!doctype html>
<html lang="${locale.language}" dir="${(ltr)?then('ltr','rtl')}">
<body style="margin:0;padding:0;background:#f4f6f9;font-family:Arial,Helvetica,sans-serif;color:#1f2937">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f9;padding:24px 0">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:8px;overflow:hidden">
<tr><td style="background:#0b2540;padding:20px 28px;color:#ffffff">
  <div style="font-size:20px;font-weight:bold;letter-spacing:.5px">Amilen Africa</div>
  <div style="font-size:13px;opacity:.85">${msg("iitaPlatform")}</div>
</td></tr>
<tr><td style="height:4px;background:#1f7ac4"></td></tr>
<tr><td style="padding:28px;font-size:15px;line-height:1.5">
  <#nested>
</td></tr>
<tr><td style="padding:16px 28px;background:#f9fafb;font-size:12px;color:#6b7280">
  ${msg("iitaInstitution")} &middot; ${msg("iitaPlatform")}<br>${msg("iitaAutomated")}
</td></tr>
</table></td></tr></table>
</body>
</html>
</#macro>
