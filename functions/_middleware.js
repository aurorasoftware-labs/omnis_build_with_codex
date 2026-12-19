import { maintenanceResponse, decorateMaintenanceHtml } from './_lib/central-maintenance.js';
export async function onRequest(context) {
  const maintenance = await maintenanceResponse(context.request);
  if (maintenance) return maintenance;
  return decorateMaintenanceHtml(await context.next());
}
