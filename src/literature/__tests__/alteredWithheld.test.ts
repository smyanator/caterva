import { withheldSentence } from '../literatureResolver';

/**
 * ADR 0184: a constant BRENDA has only for an altered enzyme is refused, and
 * the CLI lists the values and names --allow-altered.
 */
const base = {
  found: false as const, quantity: 'km' as const, logs: [], candidates: [],
  isoformsAvailable: [], variantCandidatesAvailable: [], crossSpeciesOrganismsAvailable: [],
  modesAvailable: [],
};

describe('withheldSentence: rows of an altered enzyme only', () => {
  it('lists what each row measured and names the flag', () => {
    const row = "0.0331 mM: a tagged construct ('His-tagged') (BRENDA ref 739793)";
    const s = withheldSentence({ ...base, source: 'altered_withheld', alteredValuesAvailable: [row] });
    expect(s).toContain(row);
    expect(s).toContain('Pass --allow-altered');
  });

  it('shows six of many and counts the rest', () => {
    const rows = Array.from({ length: 8 }, (_, i) => `row ${i + 1}`);
    const s = withheldSentence({ ...base, source: 'altered_withheld', alteredValuesAvailable: rows });
    expect(s).toContain('row 6; and 2 more');
    expect(s).not.toContain('row 7');
  });

  it('reads sensibly for a runner that sends no list', () => {
    const s = withheldSentence({ ...base, source: 'altered_withheld' });
    expect(s).toContain('(unnamed)');
    expect(s).not.toContain('undefined');
  });

  it('asks for both flags when every row elsewhere is altered', () => {
    const s = withheldSentence({
      ...base, source: 'cross_species_withheld',
      crossSpeciesOrganismsAvailable: ['Homo sapiens'], crossSpeciesAlteredOnly: ['Homo sapiens'],
    });
    expect(s).toContain('--allow-cross-species alone would not fill it');
    expect(s).toContain('--allow-cross-species with --allow-altered');
  });

  it('labels an altered-only organism beside a usable one', () => {
    const s = withheldSentence({
      ...base, source: 'cross_species_withheld',
      crossSpeciesOrganismsAvailable: ['Homo sapiens', 'Sus scrofa'], crossSpeciesAlteredOnly: ['Homo sapiens'],
    });
    expect(s).toContain('only for other organisms (Sus scrofa');
    expect(s).toContain('--allow-altered as well: Homo sapiens');
  });
});
