// The server puts a model to sleep after 10 idle minutes, and loading it again takes some seconds.
const IDLE = 10 * 60 * 1000;
const used = {};

export const isCold = (model) => Date.now() - (used[model] ?? -Infinity) > IDLE;
export const markUsed = (model) => { used[model] = Date.now(); };
