"""PHASE 3 Upgrade: Entity Canonicalization, Directional Intelligence, Historical Learning

Revision ID: 003_phase3_upgrade
Revises: None (run after other migrations)
Create Date: 2024-06-19 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# Revision identifiers, used by Alembic.
revision = '003_phase3_upgrade'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply PHASE 3 schema changes"""
    
    # Update raw_documents table
    op.add_column('raw_documents', sa.Column('content_hash', sa.String(), nullable=False))
    op.add_column('raw_documents', sa.Column('source_credibility', sa.Float(), server_default='0.7'))
    op.add_column('raw_documents', sa.Column('ingested_at', sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.add_column('raw_documents', sa.Column('processed_flag', sa.Boolean(), server_default='false'))
    
    # Create indexes for raw_documents
    op.create_index('idx_raw_docs_processed', 'raw_documents', ['processed_flag'])
    op.create_index('idx_raw_docs_content_hash', 'raw_documents', ['content_hash'], unique=True)
    
    # Create entity_aliases table
    op.create_table(
        'entity_aliases',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('alias_name', sa.String(), nullable=False),
        sa.Column('canonical_entity_id', sa.Integer(), nullable=False),
        sa.Column('alias_type', sa.String(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0.8'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['canonical_entity_id'], ['entities.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_entity_aliases_lookup', 'entity_aliases', ['alias_name'])
    op.create_index('idx_entity_aliases_canonical', 'entity_aliases', ['canonical_entity_id'])
    
    # Create impact_relationships table
    op.create_table(
        'impact_relationships',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source_entity_id', sa.Integer(), nullable=False),
        sa.Column('target_entity_id', sa.Integer(), nullable=False),
        sa.Column('relationship_type', sa.String(), nullable=False),
        sa.Column('impact_direction', sa.String(), nullable=False),
        sa.Column('impact_strength', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.7'),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['source_entity_id'], ['entities.id'], ),
        sa.ForeignKeyConstraint(['target_entity_id'], ['entities.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_impact_rel_source', 'impact_relationships', ['source_entity_id'])
    op.create_index('idx_impact_rel_target', 'impact_relationships', ['target_entity_id'])
    
    # Create historical_outcomes table
    op.create_table(
        'historical_outcomes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(), nullable=False),
        sa.Column('theme_name', sa.String(), nullable=True),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('impact_direction', sa.String(), nullable=False),
        sa.Column('impact_score', sa.Float(), nullable=False),
        sa.Column('outcome_strength', sa.String(), nullable=False),
        sa.Column('event_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('observation_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('market_regime', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['entity_id'], ['entities.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_historical_outcomes_entity', 'historical_outcomes', ['entity_id'])
    op.create_index('idx_historical_outcomes_date', 'historical_outcomes', ['event_date'])
    
    # Update historical_event_patterns table
    op.add_column('historical_event_patterns', sa.Column('average_return', sa.Float(), server_default='0.0'))
    op.add_column('historical_event_patterns', sa.Column('average_sector_performance', sa.Float(), server_default='0.0'))
    op.add_column('historical_event_patterns', sa.Column('average_theme_performance', sa.Float(), server_default='0.0'))
    op.add_column('historical_event_patterns', sa.Column('confidence_score', sa.Float(), server_default='0.7'))
    op.add_column('historical_event_patterns', sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.func.now()))


def downgrade() -> None:
    """Revert PHASE 3 schema changes"""
    
    # Drop indexes
    op.drop_index('idx_historical_outcomes_date', table_name='historical_outcomes')
    op.drop_index('idx_historical_outcomes_entity', table_name='historical_outcomes')
    op.drop_index('idx_impact_rel_target', table_name='impact_relationships')
    op.drop_index('idx_impact_rel_source', table_name='impact_relationships')
    op.drop_index('idx_entity_aliases_canonical', table_name='entity_aliases')
    op.drop_index('idx_entity_aliases_lookup', table_name='entity_aliases')
    op.drop_index('idx_raw_docs_content_hash', table_name='raw_documents')
    op.drop_index('idx_raw_docs_processed', table_name='raw_documents')
    
    # Drop new tables
    op.drop_table('historical_outcomes')
    op.drop_table('impact_relationships')
    op.drop_table('entity_aliases')
    
    # Revert raw_documents
    op.drop_column('raw_documents', 'processed_flag')
    op.drop_column('raw_documents', 'ingested_at')
    op.drop_column('raw_documents', 'source_credibility')
    op.drop_column('raw_documents', 'content_hash')
    
    # Revert historical_event_patterns
    op.drop_column('historical_event_patterns', 'updated_at')
    op.drop_column('historical_event_patterns', 'confidence_score')
    op.drop_column('historical_event_patterns', 'average_theme_performance')
    op.drop_column('historical_event_patterns', 'average_sector_performance')
    op.drop_column('historical_event_patterns', 'average_return')
