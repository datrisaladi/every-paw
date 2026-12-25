// Small helpers shared by the pages. Text always goes in as text, never as HTML.

export const $ = (id) => document.getElementById(id);

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

/** Sen to text: 2500 becomes "RM 25", 1250 becomes "RM 12.50". */
export function rm(sen) {
  const digits = sen % 100 ? 2 : 0;
  return `RM ${(sen / 100).toLocaleString("en-MY", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
}

/** ["Milo", "Duke", "Daisy"] becomes "Milo, Duke and Daisy". */
export function names(list) {
  return list.length < 2 ? list.join("") : `${list.slice(0, -1).join(", ")} and ${list.at(-1)}`;
}
