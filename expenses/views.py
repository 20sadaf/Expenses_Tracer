from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Category, Expense
from .forms import ExpenseForm


def expense_list(request):
    """View to list all expenses"""
    expenses = Expense.objects.all().select_related('category')
    
    # Filter by category if provided
    category_filter = request.GET.get('category')
    if category_filter:
        expenses = expenses.filter(category_id=category_filter)
    
    # Filter by date range if provided
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        expenses = expenses.filter(date__gte=date_from)
    if date_to:
        expenses = expenses.filter(date__lte=date_to)
    
    categories = Category.objects.all()
    total_amount = expenses.aggregate(total=Sum('amount'))['total'] or 0
    
    context = {
        'expenses': expenses,
        'categories': categories,
        'total_amount': total_amount,
        'category_filter': category_filter,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'expenses/expense_list.html', context)


def expense_detail(request, pk):
    """View to display a single expense detail"""
    expense = get_object_or_404(Expense, pk=pk)
    return render(request, 'expenses/expense_detail.html', {'expense': expense})


def expense_create(request):
    """View to create a new expense"""
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense created successfully!')
            return redirect('expense_list')
    else:
        form = ExpenseForm()
    
    return render(request, 'expenses/expense_form.html', {
        'form': form,
        'title': 'Add New Expense'
    })


def expense_update(request, pk):
    """View to update an existing expense"""
    expense = get_object_or_404(Expense, pk=pk)
    
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense updated successfully!')
            return redirect('expense_detail', pk=expense.pk)
    else:
        form = ExpenseForm(instance=expense)
    
    return render(request, 'expenses/expense_form.html', {
        'form': form,
        'expense': expense,
        'title': 'Edit Expense'
    })


def expense_delete(request, pk):
    """View to delete an expense"""
    expense = get_object_or_404(Expense, pk=pk)
    
    if request.method == 'POST':
        expense.delete()
        messages.success(request, 'Expense deleted successfully!')
        return redirect('expense_list')
    
    return render(request, 'expenses/expense_confirm_delete.html', {'expense': expense})


def summary(request):
    """View to display expense summary (monthly totals)"""
    now = timezone.now()
    
    # Get current month totals
    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    current_month_expenses = Expense.objects.filter(date__gte=current_month_start)
    current_month_total = current_month_expenses.aggregate(total=Sum('amount'))['total'] or 0
    
    # Get last month totals
    last_month_end = current_month_start - timedelta(days=1)
    last_month_start = last_month_end.replace(day=1)
    last_month_expenses = Expense.objects.filter(date__gte=last_month_start, date__lte=last_month_end)
    last_month_total = last_month_expenses.aggregate(total=Sum('amount'))['total'] or 0
    
    # Get current year totals
    current_year_start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    current_year_expenses = Expense.objects.filter(date__gte=current_year_start)
    current_year_total = current_year_expenses.aggregate(total=Sum('amount'))['total'] or 0
    
    # Get expenses by category for current month
    category_totals = current_month_expenses.values('category__name').annotate(
        total=Sum('amount')
    ).order_by('-total')
    
    # Get monthly totals for the last 6 months
    monthly_totals = []
    for i in range(6):
        month_start = (now.replace(day=1) - timedelta(days=30*i)).replace(day=1)
        if i > 0:
            month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        else:
            month_end = now
        
        month_expenses = Expense.objects.filter(date__gte=month_start, date__lte=month_end)
        month_total = month_expenses.aggregate(total=Sum('amount'))['total'] or 0
        monthly_totals.append({
            'month': month_start.strftime('%B %Y'),
            'total': month_total,
            'count': month_expenses.count()
        })
    
    context = {
        'current_month_total': current_month_total,
        'last_month_total': last_month_total,
        'current_year_total': current_year_total,
        'category_totals': category_totals,
        'monthly_totals': monthly_totals,
        'current_month_expenses_count': current_month_expenses.count(),
        'last_month_expenses_count': last_month_expenses.count(),
    }
    
    return render(request, 'expenses/summary.html', context)

