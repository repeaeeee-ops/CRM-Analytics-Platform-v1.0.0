import { NestFactory } from '@nestjs/core';
import { AppModule } from '../../../app.module';
import { AmoService } from '../../analytics/amo/amo.service';
import * as fs from 'fs';

async function fetchAllFields() {
  const app = await NestFactory.createApplicationContext(AppModule);
  const amoService = app.get(AmoService);
  
  try {
    console.log('🔍 Fetching all custom fields from AmoCRM...\n');
    
    // Получаем все кастомные поля для лидов
    const token = await (amoService as any).amoAuthService.getAccessToken();
    const axios = require('axios');
    
    const response = await axios.get(
      'https://ibgpropertyhkt.amocrm.ru/api/v4/leads/custom_fields',
      {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      }
    );
    
    const fields = response.data._embedded.custom_fields;
    
    console.log('='.repeat(80));
    console.log('ВСЕ КАСТОМНЫЕ ПОЛЯ В AMOCRM:');
    console.log('='.repeat(80));
    console.log('');
    
    // Сортируем по ID
    fields.sort((a: any, b: any) => a.id - b.id);
    
    const fieldMapping: any = {};
    
    for (const field of fields) {
      const name = field.name;
      const id = field.id;
      const type = field.type;
      const code = field.code || '';
      
      console.log(`${name.padEnd(50)} → ID: ${id.toString().padEnd(10)} Type: ${type.padEnd(15)} Code: ${code}`);
      
      // Создаем маппинг для копирования в код
      const key = name.toLowerCase()
        .replace(/\s+/g, '_')
        .replace(/[^\w\u0400-\u04FF_]/g, '')
        .replace(/_+/g, '_');
      
      fieldMapping[key] = id;
    }
    
    console.log('');
    console.log('='.repeat(80));
    console.log(`Всего полей: ${fields.length}`);
    console.log('='.repeat(80));
    console.log('');
    
    // Сохраняем маппинг в файл
    const mappingCode = `// Автоматически сгенерированный маппинг кастомных полей AmoCRM
// Дата: ${new Date().toISOString()}
// Всего полей: ${fields.length}

export const customFieldMapping = ${JSON.stringify(fieldMapping, null, 2)};

// Полная информация о полях:
export const customFieldsInfo = ${JSON.stringify(fields.map((f: any) => ({
  id: f.id,
  name: f.name,
  type: f.type,
  code: f.code,
  sort: f.sort,
})), null, 2)};
`;
    
    fs.writeFileSync('./custom-fields-mapping.ts', mappingCode);
    console.log('✅ Маппинг сохранен в файл: custom-fields-mapping.ts');
    console.log('');
    
    // Проверяем какие поля из требований есть в AmoCRM
    const requiredFields = [
      'Request location',
      'Customer category',
      'Lead Source',
      'Source Details',
      'Language',
      'Meeting',
      'Deal Type',
      'Decline reason',
      'First Call Speed',
      'First message speed',
      'Date of deposit',
      'Date of start',
      'Partner ID',
      'Market Request',
      'Property Type',
      'Purpose of purchase',
      'Number of bedrooms',
      'Preferred areas',
      'Comment for a partner',
      'Quality control',
      'Lead exchange',
      'Checkbox',
      'Meeting time',
      'Form name',
      'Form ID',
      'Order ID',
      'Payment ID',
      'Products',
      'Price',
      'Kontur meeting',
      'Лидоруб',
      'Агент',
    ];
    
    console.log('🔍 ПРОВЕРКА НАЛИЧИЯ ТРЕБУЕМЫХ ПОЛЕЙ:');
    console.log('='.repeat(80));
    
    let foundCount = 0;
    const missingFields: string[] = [];
    
    for (const reqField of requiredFields) {
      const found = fields.find((f: any) => 
        f.name.toLowerCase() === reqField.toLowerCase() ||
        f.name.toLowerCase().includes(reqField.toLowerCase()) ||
        reqField.toLowerCase().includes(f.name.toLowerCase())
      );
      
      if (found) {
        console.log(`✅ ${reqField.padEnd(40)} → ID: ${found.id} (${found.name})`);
        foundCount++;
      } else {
        console.log(`❌ ${reqField.padEnd(40)} → NOT FOUND`);
        missingFields.push(reqField);
      }
    }
    
    console.log('='.repeat(80));
    console.log(`Найдено: ${foundCount}/${requiredFields.length}`);
    
    if (missingFields.length > 0) {
      console.log('');
      console.log('⚠️  НЕ НАЙДЕНЫ СЛЕДУЮЩИЕ ПОЛЯ:');
      missingFields.forEach(f => console.log(`   - ${f}`));
      console.log('');
      console.log('💡 Возможно они называются по-другому или не созданы в AmoCRM');
    }
    
  } catch (error) {
    console.error('❌ Ошибка:', error.message);
    if (error.response?.data) {
      console.error('Response:', error.response.data);
    }
  } finally {
    await app.close();
  }
}

fetchAllFields();

