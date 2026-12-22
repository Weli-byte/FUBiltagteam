import { describe, it, expect, beforeEach, vi } from 'vitest';
import { loadJson, clearLoaderCache } from './loader.js';

const mockSchema = {
    type: 'object',
    required: ['schema_version', 'case_id'],
    properties: {
        schema_version: { type: 'string' },
        case_id: { type: 'string' }
    }
};

beforeEach(() => {
    clearLoaderCache();
    vi.restoreAllMocks();
});

describe('loadJson', () => {
    it('geçerli örnekte ok: true döner ve önbellekten okur', async () => {
        const mockFetch = vi.fn(async (url) => ({
            ok: true,
            json: async () =>
                url.includes('/schemas/')
                    ? mockSchema
                    : { schema_version: '1.0', case_id: 'CRLM-001' }
        }));
        vi.stubGlobal('fetch', mockFetch);

        const r1 = await loadJson('/examples/test.json', 'test');
        const r2 = await loadJson('/examples/test.json', 'test');

        expect(r1.ok).toBe(true);
        expect(r2.ok).toBe(true);
        expect(mockFetch).toHaveBeenCalledTimes(2); // 1 veri + 1 şema, ikinci çağrı cache'ten
    });

    it('farklı schema_version için reason: schema_version döner', async () => {
        vi.stubGlobal('fetch', vi.fn(async () => ({
            ok: true,
            json: async () => ({ schema_version: '2.0', case_id: 'CRLM-001' })
        })));

        const r = await loadJson('/examples/v2.json', 'test');
        expect(r.ok).toBe(false);
        expect(r.reason).toBe('schema_version');
    });

    it('eksik veya hatalı alanda ok: false ve instancePath içeren mesaj döner', async () => {
        vi.stubGlobal('fetch', vi.fn(async (url) => ({
            ok: true,
            json: async () =>
                url.includes('/schemas/')
                    ? mockSchema
                    : { schema_version: '1.0', case_id: 12345 } // string olmalıydı
        })));

        const r = await loadJson('/examples/bad.json', 'test');
        expect(r.ok).toBe(false);
        expect(r.reason).toBe('schema_validation');
        expect(r.message).toContain('/case_id');
    });
});
