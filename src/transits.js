export function compareTransits(natal, transit) {
  const birthPositions = new Map(natal.planets.map(body => [body.name, body]));
  const risingSign = Math.floor(natal.ascendant.longitude / 30);
  return transit.planets.map(body => {
    const birth = birthPositions.get(body.name);
    const difference = Math.abs(body.longitude - birth.longitude);
    return {
      name: body.name,
      birth,
      position: body,
      natalHouse: (Math.floor(body.longitude / 30) - risingSign + 12) % 12 + 1,
      separation: Math.min(difference, 360 - difference)
    };
  });
}
