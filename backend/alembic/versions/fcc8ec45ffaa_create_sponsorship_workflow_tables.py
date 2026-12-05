"""Create sponsorship workflow tables

Revision: fcc8ec45ffaa
"""

from alembic import op
import sqlalchemy as sa


revision = 'fcc8ec45ffaa'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('timezone', sa.String(length=80), nullable=False),
        sa.Column('accepts_inquiries', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )
    op.create_table(
        'staff',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=160), nullable=False),
        sa.Column('password_hash', sa.String(length=200), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
    )
    op.create_table(
        'partnerships',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_id', sa.Integer(), nullable=False),
        sa.Column('organization', sa.String(length=100), nullable=False),
        sa.Column('contact_name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=160), nullable=False),
        sa.Column('interest', sa.String(length=60), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('stage', sa.String(length=30), nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=True),
        sa.Column('next_action', sa.String(length=240), nullable=False),
        sa.Column('follow_up', sa.Date(), nullable=True),
        sa.Column('proposed_cents', sa.Integer(), nullable=True),
        sa.Column('agreed_cents', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.CheckConstraint("stage != 'Confirmed' OR agreed_cents IS NOT NULL", name='confirmed_amount'),
        sa.CheckConstraint("stage IN ('New', 'Prospect', 'Contacted', 'Meeting booked', 'Proposal sent', 'Negotiating', 'Confirmed', 'Declined')", name='partnership_stage'),
        sa.CheckConstraint('agreed_cents >= 0 AND agreed_cents <= 99999999999', name='agreed_cents_range'),
        sa.CheckConstraint('proposed_cents >= 0 AND proposed_cents <= 99999999999', name='proposed_cents_range'),
        sa.ForeignKeyConstraint(['event_id'], ['events.id']),
        sa.ForeignKeyConstraint(['owner_id'], ['staff.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_partnerships_event_id', 'partnerships', ['event_id'])

    op.create_table(
        'staff_sessions',
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('staff_id', sa.Integer(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['staff_id'], ['staff.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('token_hash'),
    )
    op.create_index('ix_staff_sessions_expires_at', 'staff_sessions', ['expires_at'])
    op.create_index('ix_staff_sessions_staff_id', 'staff_sessions', ['staff_id'])

    op.create_table(
        'activities',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('partnership_id', sa.Integer(), nullable=False),
        sa.Column('actor_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(length=45), nullable=False),
        sa.Column('changes', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['actor_id'], ['staff.id']),
        sa.ForeignKeyConstraint(['partnership_id'], ['partnerships.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_activities_partnership_id', 'activities', ['partnership_id'])

    op.create_table(
        'deliverables',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('partnership_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=140), nullable=False),
        sa.Column('status', sa.String(length=25), nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=True),
        sa.Column('due_on', sa.Date(), nullable=True),
        sa.Column('proof_url', sa.String(length=2048), nullable=True),
        sa.Column('notes', sa.String(length=1000), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.CheckConstraint("status != 'Delivered' OR (proof_url IS NOT NULL AND (proof_url LIKE 'https://_%' OR proof_url LIKE 'http://_%'))", name='delivered_proof'),
        sa.CheckConstraint("status IN ('Planned', 'In progress', 'Delivered', 'Canceled')", name='deliverable_status'),
        sa.ForeignKeyConstraint(['owner_id'], ['staff.id']),
        sa.ForeignKeyConstraint(['partnership_id'], ['partnerships.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_deliverables_partnership_id', 'deliverables', ['partnership_id'])

    op.create_table(
        'recaps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('partnership_id', sa.Integer(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('source', sa.String(length=20), nullable=False),
        sa.Column('prompt_version', sa.String(length=30), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('evidence', sa.JSON(), nullable=False),
        sa.Column('gaps', sa.JSON(), nullable=False),
        sa.Column('warning', sa.String(length=160), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('approver_id', sa.Integer(), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.CheckConstraint("source IN ('model', 'simulated', 'template')", name='recap_source'),
        sa.CheckConstraint('(approved_at IS NULL AND approver_id IS NULL) OR (approved_at IS NOT NULL AND approver_id IS NOT NULL)', name='recap_approval'),
        sa.ForeignKeyConstraint(['approver_id'], ['staff.id']),
        sa.ForeignKeyConstraint(['created_by'], ['staff.id']),
        sa.ForeignKeyConstraint(['partnership_id'], ['partnerships.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_recaps_partnership_id', 'recaps', ['partnership_id'])



def downgrade():
    op.drop_table('recaps')
    op.drop_table('deliverables')
    op.drop_table('activities')
    op.drop_table('staff_sessions')
    op.drop_table('partnerships')
    op.drop_table('staff')
    op.drop_table('events')
