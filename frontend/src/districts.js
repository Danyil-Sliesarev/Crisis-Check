// District names follow the Statistical Office of the Slovak Republic.
// https://volby.statistics.sk/nrsr/nrsr2002/webdata/slov/regis/okres.htm
export const districtsByRegion = {
  "Košický kraj": ["Gelnica", "Košice I", "Košice II", "Košice III", "Košice IV", "Košice-okolie", "Michalovce", "Rožňava", "Sobrance", "Spišská Nová Ves", "Trebišov"],
  "Bratislavský kraj": ["Bratislava I", "Bratislava II", "Bratislava III", "Bratislava IV", "Bratislava V", "Malacky", "Pezinok", "Senec"],
  "Trnavský kraj": ["Dunajská Streda", "Galanta", "Hlohovec", "Piešťany", "Senica", "Skalica", "Trnava"],
  "Trenčiansky kraj": ["Bánovce nad Bebravou", "Ilava", "Myjava", "Nové Mesto nad Váhom", "Partizánske", "Považská Bystrica", "Prievidza", "Púchov", "Trenčín"],
  "Nitriansky kraj": ["Komárno", "Levice", "Nitra", "Nové Zámky", "Šaľa", "Topoľčany", "Zlaté Moravce"],
  "Žilinský kraj": ["Bytča", "Čadca", "Dolný Kubín", "Kysucké Nové Mesto", "Liptovský Mikuláš", "Martin", "Námestovo", "Ružomberok", "Turčianske Teplice", "Tvrdošín", "Žilina"],
  "Banskobystrický kraj": ["Banská Bystrica", "Banská Štiavnica", "Brezno", "Detva", "Krupina", "Lučenec", "Poltár", "Revúca", "Rimavská Sobota", "Veľký Krtíš", "Zvolen", "Žarnovica", "Žiar nad Hronom"],
  "Prešovský kraj": ["Bardejov", "Humenné", "Kežmarok", "Levoča", "Medzilaborce", "Poprad", "Prešov", "Sabinov", "Snina", "Stará Ľubovňa", "Stropkov", "Svidník", "Vranov nad Topľou"],
};

export const cities = ["Bratislava", "Košice"];
const districts = Object.values(districtsByRegion).flat();
const locations = ["", ...cities, ...districts];

function districtKey(name) {
  return name.normalize("NFD").toLowerCase().replace(/[^a-z0-9]/g, "");
}

export function matchesDistrict(region, district) {
  const regionKey = districtKey(region);
  const districtName = districtKey(district);
  if (!districtName || regionKey === districtName) return true;
  if (districtName === "kosice") return /^kosice(i|ii|iii|iv)$/.test(regionKey);
  if (districtName === "bratislava") return /^bratislava(i|ii|iii|iv|v)$/.test(regionKey);
  return false;
}

export function districtValue(saved) {
  return locations.find(name => districtKey(name) === districtKey(saved)) ?? saved;
}

export function isKnownDistrict(name) {
  return locations.includes(name);
}

export function districtLabel(district) {
  if (!district) return "Celé Slovensko";
  return cities.includes(district) ? `${district} (mesto)` : district;
}
