function decimalParts(value) {
  const [significand, exponent = "0"] = value.toLowerCase().split("e");
  const [integer, fraction = ""] = significand.replace(/^[+-]/, "").split(".");
  const significant = (integer + fraction).replace(/^0+/, "");
  if (!significant) return {sign: 0, magnitude: 0n, digits: ""};
  return {
    sign: value.startsWith("-") ? -1 : 1,
    magnitude: BigInt(significant.length - fraction.length) + BigInt(exponent),
    digits: significant.replace(/0+$/, ""),
  };
}

function compareDecimals(left, right) {
  const a = decimalParts(left);
  const b = decimalParts(right);
  if (a.sign !== b.sign) return a.sign - b.sign;
  if (a.magnitude !== b.magnitude) return a.sign * (a.magnitude < b.magnitude ? -1 : 1);
  return a.digits === b.digits ? 0 : a.sign * (a.digits < b.digits ? -1 : 1);
}

for (const region of document.querySelectorAll(".table-region")) {
  const table = region.querySelector("table");
  const controls = region.previousElementSibling;
  const language = document.documentElement.lang;
  const collator = new Intl.Collator(language, {numeric: true, sensitivity: "base"});
  const rows = [...table.querySelectorAll("[data-row]")];
  const original = new Map(rows.map((row, index) => [row, index]));
  if (controls?.classList.contains("controls")) {
    const field = controls.querySelector("input");
    const count = controls.querySelector("output");
    field.addEventListener("input", () => {
      const query = field.value.trim().toLocaleLowerCase(language);
      let visible = 0;
      for (const row of rows) {
        if (row.hasAttribute("data-summary")) continue;
        row.hidden = !row.textContent.toLocaleLowerCase(language).includes(query);
        if (!row.hidden) visible++;
      }
      count.textContent = language.startsWith("es") ? `${visible} filas` : `${visible} rows`;
    });
  }
  for (const button of table.querySelectorAll("[data-sort]")) {
    button.addEventListener("click", () => {
      const heading = button.closest("th");
      const old = heading.getAttribute("aria-sort");
      table.querySelector("[aria-sort]")?.removeAttribute("aria-sort");
      for (const arrow of table.querySelectorAll("[data-sort] span")) arrow.textContent = "↕";
      const direction = old === "ascending" ? -1 : old === "descending" ? 0 : 1;
      if (direction) heading.setAttribute("aria-sort", direction === 1 ? "ascending" : "descending");
      button.querySelector("span").textContent = direction === 1 ? "↑" : direction === -1 ? "↓" : "↕";
      const index = Number(button.dataset.sort);
      for (const body of table.tBodies) {
        // Summary rows also delimit independent runs within a group.
        let run = [];
        const reorder = (anchor) => {
          run.sort((left, right) => {
            const a = left.cells[index].dataset;
            const b = right.cells[index].dataset;
            const comparison = a.kind === "number" && b.kind === "number"
              ? compareDecimals(a.value, b.value)
              : a.kind === "number" ? -1 : b.kind === "number" ? 1
                : collator.compare(a.value, b.value);
            return direction * comparison || original.get(left) - original.get(right);
          });
          for (const row of run) body.insertBefore(row, anchor);
          run = [];
        };
        for (const row of [...body.rows]) {
          if (row.hasAttribute("data-row") && !row.hasAttribute("data-summary")) run.push(row);
          else reorder(row);
        }
        reorder(null);
      }
    });
  }
}
