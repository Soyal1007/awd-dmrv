"""
Carbon Credit Calculator
"""

import hashlib
import json
from datetime import datetime


class CarbonCreditCalculator:

    GWP_CH4_100yr = 28

    def __init__(self, gwp_timeframe='100yr'):
        self.gwp = self.GWP_CH4_100yr

    def calculate_credits(self, field_data, confidence_threshold=0.7):
        ch4_baseline = field_data['ch4_baseline']
        ch4_actual = field_data['ch4_total']
        area = field_data['area_ha']
        confidence = field_data['compliance_score']

        ch4_reduction_per_ha = ch4_baseline - ch4_actual
        ch4_reduction_total = ch4_reduction_per_ha * area
        co2e_reduction = ch4_reduction_total * self.gwp
        credits_gross = co2e_reduction / 1000

        if confidence >= confidence_threshold:
            buffer_pct = max(0, (1 - confidence)) * 50
            credits_net = credits_gross * (1 - buffer_pct / 100)
            status = "APPROVED"
        else:
            buffer_pct = 100
            credits_net = 0
            status = "BELOW_THRESHOLD"

        evidence = json.dumps({
            'field_id': field_data['field_id'],
            'ch4_baseline': ch4_baseline,
            'ch4_actual': ch4_actual,
            'confidence': confidence,
            'timestamp': datetime.now().isoformat(),
        }, sort_keys=True)

        evidence_hash = hashlib.sha256(evidence.encode()).hexdigest()

        return {
            'field_id': field_data['field_id'],
            'status': status,
            'ch4_baseline_kg_ha': ch4_baseline,
            'ch4_actual_kg_ha': ch4_actual,
            'ch4_reduction_kg_ha': round(ch4_reduction_per_ha, 1),
            'ch4_reduction_total_kg': round(ch4_reduction_total, 1),
            'gwp_factor': self.gwp,
            'co2e_reduction_kg': round(co2e_reduction, 1),
            'credits_gross_tco2e': round(credits_gross, 4),
            'confidence_score': round(confidence, 3),
            'buffer_discount_pct': round(buffer_pct, 1),
            'credits_net_tco2e': round(credits_net, 4),
            'credits_per_ha': round(credits_net / area if area > 0 else 0, 4),
            'evidence_hash': evidence_hash,
            'calculation_timestamp': datetime.now().isoformat(),
            'methodology': 'SAR-Optical Fusion dMRV v1.0',
        }

    def generate_batch_report(self, fields, confidence_threshold):
        results = []
        total_credits = 0
        approved = 0

        for field in fields:
            credit = self.calculate_credits(field, confidence_threshold)
            results.append(credit)
            if credit['status'] == 'APPROVED':
                total_credits += credit['credits_net_tco2e']
                approved += 1

        return {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'total_fields': len(fields),
                'approved': approved,
                'rejected': len(fields) - approved,
                'confidence_threshold': confidence_threshold,
                'total_credits_tco2e': round(total_credits, 2),
            },
            'field_results': results,
        }