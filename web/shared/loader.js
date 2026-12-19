import Ajv from 'ajv';

const ajv = new Ajv({ allErrors: true });
const cache = new Map();
const validators = new Map();

export function clearLoaderCache() {
    cache.clear();
    validators.clear();
}

export async function loadJson(url, schemaName) {
    if (cache.has(url)) {
        return cache.get(url);
    }

    let data;
    try {
        const res = await fetch(url);
        if (!res.ok) {
            return {
                ok: false,
                reason: 'http_error',
                message: `Dosya yüklenemedi: HTTP ${res.status} (${url})`
            };
        }
        data = await res.json();
    } catch (err) {
        return {
            ok: false,
            reason: 'fetch_error',
            message: `JSON okunamadı: ${err.message}`
        };
    }

    if (!data.schema_version || !String(data.schema_version).startsWith('1.')) {
        return {
            ok: false,
            reason: 'schema_version',
            message: `Bu dosya yeni veya farklı bir şema sürümüyle (${data.schema_version ?? 'yok'}) üretilmiş. Beklenen: 1.x`
        };
    }

    if (schemaName) {
        if (!validators.has(schemaName)) {
            const schemaRes = await fetch(`/schemas/${schemaName}.schema.json`);
            if (!schemaRes.ok) {
                return {
                    ok: false,
                    reason: 'schema_not_found',
                    message: `Şema dosyası bulunamadı: /schemas/${schemaName}.schema.json`
                };
            }
            const schema = await schemaRes.json();
            validators.set(schemaName, ajv.compile(schema));
        }

        const validate = validators.get(schemaName);
        const valid = validate(data);
        if (!valid) {
            const details = validate.errors
                .map((e) => `${e.instancePath || '/'} ${e.message}`)
                .join('; ');
            console.error(`[loader] Şema doğrulama hatası (${schemaName}):`, details);
            return {
                ok: false,
                reason: 'schema_validation',
                errors: validate.errors,
                message: `Şema hatası (${schemaName}): ${details}`
            };
        }
    }

    const result = { ok: true, data };
    cache.set(url, result);
    return result;
}
