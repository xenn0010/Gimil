export interface GimilOptions {
  apiKey?: string;
  baseUrl?: string;
  context?: Record<string, any>;
  autoCapture?: boolean;
}

export interface ErrorContext {
  [key: string]: any;
}

export interface FeatureOptions {
  priority?: "low" | "medium" | "high";
  context?: Record<string, any>;
}

export interface MissionOptions {
  payload?: Record<string, any>;
  integrationId?: string;
}

export interface GimilResponse {
  runId?: string;
  status?: string;
  error?: string;
  sent?: boolean;
}

export class GimilError extends Error {
  constructor(message: string);
}

export class Gimil {
  constructor(options?: GimilOptions);

  reportError(error: Error, context?: ErrorContext): Promise<GimilResponse>;

  requestFeature(
    title: string,
    description: string,
    options?: FeatureOptions
  ): Promise<GimilResponse>;

  runMission(objective: string, options?: MissionOptions): Promise<GimilResponse>;

  getStatus(runId: string): Promise<GimilResponse>;

  wrap<T extends (...args: any[]) => Promise<any>>(
    fn: T,
    context?: ErrorContext
  ): T;

  wrapSync<T extends (...args: any[]) => any>(fn: T, context?: ErrorContext): T;
}

export function init(options?: GimilOptions): Gimil;

export default Gimil;
